---
title: "Your Memory Limit Is a Suggestion"
date: 2026-12-30
categories:
  - linux
  - kubernetes
---
# Your Memory Limit Is a Suggestion

A memory limit reads like a promise: this program will use no more than this
much. The promise is not the one the kernel makes. A memory limit decides what
happens when a program wants more, and there are two answers: the program spills
into swap and carries on, or the program is killed. You should be the one
choosing which, and unless you look, a default chooses for you.

## The limit that stopped nothing

I set a memory limit of 8 MiB on a process and had the process touch 64 MiB.
Nothing killed the process, which finished normally.

```python
# touch.py: touch 64 MiB, then ask the kernel what the kernel saw
from pathlib import Path

group = Path("/proc/self/cgroup").read_text().strip().split("::", 1)[1]
root = Path("/sys/fs/cgroup") / group.lstrip("/")
for name in ("memory.max", "memory.swap.max"):
    print(f"{name}: {(root / name).read_text().strip()}", flush=True)

block = bytearray(64 * 1024 * 1024)
for offset in range(0, len(block), 4096):
    block[offset] = 1

print("allocation: succeeded")
for name in ("memory.current", "memory.swap.current", "memory.events"):
    print(f"--- {name}")
    print((root / name).read_text().strip())
```

```console
$ systemd-run --user --wait --pipe -q -d -p MemoryMax=8M python3 touch.py
memory.max: 8388608
memory.swap.max: max
allocation: succeeded
--- memory.current
8228864
--- memory.swap.current
64290816
--- memory.events
low 0
high 0
max 578
oom 0
oom_kill 0
oom_group_kill 0
sock_throttled 0
```

The limit was not ignored. The process's cgroup hit the limit 578 times
(`max 578`) and held just under 8 MiB of memory, as asked. The other 61 MiB or so
went to swap, about which `MemoryMax` says nothing. On this machine (Linux 7.2.7)
swap is [zram][zram], which is compressed RAM, so the "contained" process was
still spending the machine's RAM in compressed form.

## Closing the other door

To make 8 MiB mean 8 MiB, say where the overflow may go: nowhere.

```console
$ systemd-run --user --wait --pipe -d -p MemoryMax=8M -p MemorySwapMax=0 python3 touch.py
[...]
memory.max: 8388608
memory.swap.max: 0
          Finished with result: oom-kill
Main processes terminated with: code=killed, status=9/KILL
[...]
```

Same program, same memory limit, opposite outcome. With nowhere to push the
program's pages, the kernel kills the process. (A shell running a process
directly reports [exit status 137][exit] for a kill like this one; `systemd-run`
itself exits 1.)

Neither run is wrong. With swap available, reaching `memory.max` starts moving
pages into swap, [killing only when unable to reclaim enough memory][kmax]. A
hard limit needs both [`memory.max`][kmax] and [`memory.swap.max`][kswap]
([`MemoryMax=`][smax] and [`MemorySwapMax=`][sswap] in systemd). The trap is
that either half reads back correctly on its own: ask for the memory limit and
you get the number you set.

## Kubernetes chooses for you

Pods have memory limits too, so which of the two answers does a pod get? On a
node with swap, the kubelet decides, in
[`GetContainerSwapBehavior`](https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/kubelet/kuberuntime/kuberuntime_container_linux.go#L438).
At v1.38.0, with default feature gates, a container gets swap only if all of
these conditions hold:

- [the node is configured for `LimitedSwap`](https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/kubelet/kuberuntime/kuberuntime_container_linux.go#L453) (otherwise: no swap);
- [the node has the swap controller and cgroups v2](https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/kubelet/kuberuntime/kuberuntime_container_linux.go#L454-L456);
- [the pod is *Burstable* and not critical](https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/kubelet/cm/helpers.go#L53);
- [the container has a memory request that differs from the container's memory limit](https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/kubelet/cm/helpers.go#L57) (pod-level resources aside).

If any condition fails, the kubelet's answer is `NoSwap`, which on a cgroup v2
node with the swap controller means
[asking the container runtime for `memory.swap.max = 0`][noswap]: the second door
closed, as in the second run above.

So the choice is made by the pod's quality-of-service class, which most manifests
never name. A *Guaranteed* pod is [never Burstable][qos-shape].
([Setting pod-level resources aside][qos-pod], a pod is Guaranteed when
[every container][qos-all] sets CPU and memory limits, with
[requests equal to those limits][qos-shape].) Whatever swap behavior the node is
configured for, the kubelet asks for zero swap for a Guaranteed pod's containers
on a cgroup v2 node with the swap controller.

One exception is arriving. v1.38 adds a `WorkloadControlledSwap` feature — [alpha
and off by default][gate] — that lets a workload
[set a swap limit explicitly][explicit]. With the feature on, "Guaranteed" no
longer implies "no swap" by itself.

Source code is a claim about what should happen. Here is what did happen, on a
one-node k3s cluster (v1.36.3+k3s1) whose kubelet is configured to offer swap:

```yaml
memorySwap: {swapBehavior: LimitedSwap}
```

I ran the same container twice with a 128 MiB memory limit: once with only limits
written, once with a 64 MiB memory request beside the limits.

```yaml
# Guaranteed (by derivation: only limits are written)
resources: {limits: {memory: 128Mi, cpu: 200m}}
# Burstable
resources: {requests: {memory: 64Mi}, limits: {memory: 128Mi, cpu: 200m}}
```

Each container printed the container's own cgroup files. Side by side:

```text
                    guaranteed    burstable
memory.max           134217728    134217728
memory.swap.max              0     34168832
memory.oom.group             1            1
```

One added line in the manifest turned a hard limit into a soft one. The Burstable
pod may also use about 33 MiB of swap, a figure taken from the pod's memory
*request* rather than the limit: the kubelet
[takes the request as a share of the node's memory, and gives the container that share of the node's swap][share].
For the Guaranteed pod, the kubelet at v1.36.3 asks the runtime for zero swap
explicitly, after a
[request-equals-limit test](https://github.com/kubernetes/kubernetes/blob/v1.36.3/pkg/kubelet/kuberuntime/kuberuntime_container_linux.go#L250).

## The price of a hard limit

A hard limit sounds like the obvious choice, until you see what the kill takes
with it. Look at the `memory.oom.group` line of the table. With `memory.oom.group`
at 1, an OOM kill in a container's cgroup takes not just the process that touched
the page but all of the container's processes together (except any process
[exempted from the OOM killer][kgroup-exempt]).

A third pod — with only limits written (128 MiB) — ran the script below as
`python3 -u -c`. In the script, only the child process goes over the limit. The
[`-u` flag][pyu] keeps the parent's first line from being lost in a buffer.

```python
import subprocess, sys
print("parent: started")
child = subprocess.run([sys.executable, "-c",
    "b = bytearray(400 * 1024 * 1024)\n"
    "for i in range(0, len(b), 4096): b[i] = 1\n"
    "print('child: survived')"])
print(f"parent: alive, child returncode {child.returncode}")
```

```text
$ kubectl logs breach
parent: started
```

`parent: started` is the whole log. The parent process — ready to report the child's
exit status — never got the chance. The pod ended `OOMKilled`, exit code 137.

So on a cgroup v2 node with [the kubelet's default settings][oom-default] (under
which the kubelet [sets `memory.oom.group`][oom-set]), an OOM kill in a container
is all-or-nothing. When the kernel has to OOM-kill in a database with a process
per connection, or a build with parallel workers, the database or build does not
just lose one worker, but every worker. (The kernel's own default is
[to kill one process][kgroup], and a node can ask for the kernel's default with
the kubelet setting [`singleProcessOOMKill`][oom-default].)

## Pick your failure

Neither answer is free. A soft limit keeps the program running by spending swap
you may not have budgeted for. A hard limit keeps your budget by killing the
whole container. The mistake is not picking either one; the mistake is believing
you picked one while running the other.

For a service whose restart is cheap and whose neighbors matter, take the hard
limit, and size the limit from a measured peak. For work that is expensive to
lose, a soft limit may be what you want — on purpose, with swap you have planned.

Then write the choice down. If every container sets CPU and memory limits and no
requests, Kubernetes [fills in matching requests][defaults], and you get a
Guaranteed pod without having asked for that class. Someone later adds a smaller
memory request to pack the node more tightly, the pod
[becomes Burstable][qos-shape], and on a `LimitedSwap` node your hard limit
quietly softens. Nothing reports an error. State both requests and limits, even
where the default already gives you what you want.

And check what you are running today. For a systemd service (add `--user` for a
user unit):

```console
$ dir=/sys/fs/cgroup$(systemctl show -P ControlGroup myapp.service)
$ head "$dir"/memory.max "$dir"/memory.swap.max "$dir"/memory.swap.current "$dir"/memory.events
```

A number in `memory.max` beside `max` in `memory.swap.max`, on a host with swap,
is a soft limit. A climbing `max` counter in [`memory.events`][kevents] with
`oom_kill 0` means the unit is hitting the limit without being killed;
`memory.swap.current` shows whether swap is absorbing the excess.

[explicit]: https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/kubelet/kuberuntime/kuberuntime_container_linux.go#L403-L414
[zram]: https://github.com/torvalds/linux/blob/v7.2/Documentation/admin-guide/blockdev/zram.rst
[exit]: https://www.gnu.org/software/bash/manual/html_node/Exit-Status.html
[kmax]: https://github.com/torvalds/linux/blob/v7.2/Documentation/admin-guide/cgroup-v2.rst?plain=1#L1380-L1383
[kswap]: https://github.com/torvalds/linux/blob/v7.2/Documentation/admin-guide/cgroup-v2.rst?plain=1#L1846-L1851
[smax]: https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html#MemoryMax=bytes
[sswap]: https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html#MemorySwapMax=bytes
[noswap]: https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/kubelet/kuberuntime/kuberuntime_container_linux.go#L728-L739
[qos-pod]: https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/apis/core/v1/helper/qos/qos.go#L43-L46
[qos-all]: https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/apis/core/v1/helper/qos/qos.go#L63-L72
[qos-shape]: https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/apis/core/v1/helper/qos/qos.go#L111-L119
[gate]: https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/features/kube_features.go#L2277-L2279
[share]: https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/kubelet/cm/helpers_linux.go#L82-L84
[kgroup]: https://github.com/torvalds/linux/blob/v7.2/Documentation/admin-guide/cgroup-v2.rst?plain=1#L1450-L1459
[kgroup-exempt]: https://github.com/torvalds/linux/blob/v7.2/Documentation/admin-guide/cgroup-v2.rst?plain=1#L1461-L1462
[kevents]: https://github.com/torvalds/linux/blob/v7.2/Documentation/admin-guide/cgroup-v2.rst?plain=1#L1468
[pyu]: https://docs.python.org/3/using/cmdline.html#cmdoption-u
[oom-default]: https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/kubelet/kubelet.go#L814-L818
[oom-set]: https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/kubelet/kuberuntime/kuberuntime_container_linux.go#L528-L534
[defaults]: https://github.com/kubernetes/kubernetes/blob/v1.38.0/pkg/apis/core/v1/defaults.go#L170-L187
