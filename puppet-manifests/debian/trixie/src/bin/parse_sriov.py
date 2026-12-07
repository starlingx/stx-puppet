#!/usr/bin/python3
#
# Copyright (c) 2025-2026 Wind River Systems, Inc.
#
# SPDX-License-Identifier: Apache-2.0
#

from collections import defaultdict
import errno
import json
import os
import re
import subprocess
import sys
import time
import yaml

DRIVER_NONE = "NONE"
DRIVER_VFIO = "vfio-pci"
SRIOV_NUMVFS_FILE = "sriov_numvfs"
MAX_UP_RETRIES = 10
UP_RETRY_INTERVAL = 0.2

SYS_BUS_PCI_DEVICES = "/sys/bus/pci/devices"
DEV_VFIO = "/dev/vfio"
PROC_CMDLINE = "/proc/cmdline"

# Max seconds to wait for a single sriov_numvfs write before giving up. A
# healthy teardown/create completes in well under a second; anything longer
# means the write is blocked on a VF still held by userspace.
SRIOV_WRITE_TIMEOUT = 10


def execute_command(command_to_run):
    """
    Executes a shell command and captures its output.

    Args:
        command_to_run (list): Command and arguments as a list of strings.

    Returns:
        tuple: (bool success/fail, str cmd output or error message)
    """
    message = ""
    try:
        result = subprocess.run(
            command_to_run,
            capture_output=True,
            text=True,
            check=True,
            encoding='utf-8',
            timeout=30
        )
        res = True

        if result.stdout:
            message += f"stdout: {result.stdout.strip()}"
        if result.stderr:
            # ignore message if ADDR was already bound to the driver
            if "skipping" not in result.stderr.strip().lower():
                message += f"\nstderr: {result.stderr.strip()}"
                res = False

        return res, message.strip()

    except subprocess.CalledProcessError as e:
        error_message = f"CalledProcessError. Error Code: {e.returncode}.\n"
        if e.stdout:
            error_message += f"  (stdout):\n{e.stdout.strip()}\n"
        if e.stderr:
            error_message += f"  (stderr):\n{e.stderr.strip()}\n"
        return False, error_message.strip()

    except (subprocess.TimeoutExpired, subprocess.SubprocessError) as e:
        error_message = f"Exception: {type(e).__name__}: {e}"
        return False, error_message

    except OSError as e:
        error_message = f"OSError (command not found?): {type(e).__name__}: {e}"
        return False, error_message


def chunk_list(addresses, size):
    """
    Splits a list into chunks of a specified size.

    Args:
        addresses (list): List of addresses to split.
        size (int): Maximum size of each chunk.

    Yields:
        list: Sublist of addresses.
    """
    for i in range(0, len(addresses), size):
        yield addresses[i:i + size]


def load_module(module_name):
    """
    Loads a kernel module using modprobe.

    Args:
        module_name (str): Name of the module to load.
    Returns:
        tuple: (bool success/fail, str modprobe output or error message)
    """

    command = ["/usr/sbin/modprobe", module_name]
    res, message = execute_command(command)
    return res, message


def load_driver(driver):
    """
    Loads and configures the specified driver,
    including special handling for vfio-pci.

    Args:
        driver (str): Name of the driver to load.

    Returns:
        bool: True if successful, False otherwise.
    """
    if driver == DRIVER_NONE:
        print("Driver Not informed.")

    elif driver == DRIVER_VFIO:
        # Load the vfio-pci driver with parameters
        command = ["/usr/sbin/modprobe", "vfio-pci",
                    "enable_sriov=1", "disable_idle_d3=1"]
        res, message = execute_command(command)
        if not res:
            print(f'ERROR: modprobe vfio-pci: {message}')
            return res

        # enable_sriov
        res, message = execute_command([
            "/bin/sh", "-c",
            "echo 1 > /sys/module/vfio_pci/parameters/enable_sriov"])
        if not res:
            print(f'ERROR: vfio_pci enable_sriov: {message}')
            return res

        # disable_idle_d3
        res, message = execute_command([
            "/bin/sh", "-c",
            "echo 1 > /sys/module/vfio_pci/parameters/disable_idle_d3"])
        if not res:
            print(f'ERROR: vfio_pci disable_idle_d3: {message}')
            return res

        print(f"Driver bound: {driver}")
    else:
        # load the driver (i.e: iavf, ixgbevf )
        res, message = load_module(driver)
        if not res:
            print(f'ERROR: modprobe {driver}: {message}')
            return res
        print(f"Driver bound: {driver}")

    return True


def sriov_bind(driver, addresses):
    """
    Binds a list of SR-IOV VFs to a specified driver.

    Args:
        driver (str): Driver name to bind.
        addresses (list): List of PCI addresses of VFs.

    Returns:
        bool: True if all bindings were successful, False otherwise.
    """
    res = load_driver(driver)
    if not res:
        return res

    # No driver informed, ignore dpdk-devbind.py for these VFs
    if driver == DRIVER_NONE:
        for chunk in chunk_list(addresses, 15):
            addr_list = " ".join(chunk)
            print(f'IGNORE sriov_vf_bind for VFs:{addr_list}')
        return True

    # Bind the VF to the driver
    # dpdk-devbind.py accepts multiple ADDR at same time
    # dpdk-devbind.py --bind=vfio-pci 0000:07:02.3 0000:07:02.4 0000:07:02.5
    driver_param = "--bind=" + driver

    for chunk in chunk_list(addresses, 15):
        addr_list = " ".join(chunk)
        command = ["/usr/share/starlingx/scripts/dpdk-devbind.py",
                    driver_param] + chunk
        ret, message = execute_command(command)

        if ret is True:
            print(f'sriov_vf_bind driver: {driver} - VFs:{addr_list}')
        else:
            print(f'Error: sriov_vf_bind driver: {driver} - VFs:{addr_list} : {message}')
            res = False

    return res


def set_max_tx_rate(port, vfnumber, max_tx_rate):
    """
    Sets the maximum transmit rate for a specific VF on a port.

    Args:
        port (str): Network interface name.
        vfnumber (int): VF index.
        max_tx_rate (int): Maximum transmit rate in Mbps.
    """
    res = True
    message = ""
    for _ in range(5):
        command = ["ip", "link", "set", port,
                    "vf", str(vfnumber), "max_tx_rate", str(max_tx_rate)]
        res, message = execute_command(command)
        if res:
            print(f'sriov_vf_ratelimit: {max_tx_rate} port: {port} vf: {vfnumber}')
            break
        time.sleep(1)

    if not res:
        print(f'ERROR: sriov_vf_ratelimit: {max_tx_rate} port: {port}'
              f' vf: {vfnumber} msg: {message}')

    return res


def _get_vf_netdev(vf_addr):
    """
    Get the network device name for a VF given its PCI address.

    Looks up /sys/bus/pci/devices/<vf_addr>/net/ to find the netdev.

    Args:
        vf_addr (str): PCI address of the VF (e.g., "0000:0d:02.0").

    Returns:
        str or None: The netdev name (e.g., "enp13s0f2v0"), or None if not found.
    """
    net_dir = f"/sys/bus/pci/devices/{vf_addr}/net"
    if not os.path.isdir(net_dir):
        return None

    try:
        entries = os.listdir(net_dir)
        if entries:
            return entries[0]
    except OSError:
        pass

    return None


def set_vf_channels(vf_addr, vf_channels):
    """
    Sets the number of combined channels (queues) for a VF using ethtool.

    Uses 'ethtool -L <vf_netdev> combined <channels>' to configure
    the channel count on the VF's own network device.

    Args:
        vf_addr (str): PCI address of the VF (e.g., "0000:0d:02.0").
        vf_channels (int): Number of combined channels to set.

    Returns:
        bool: True if successful, False otherwise.
    """
    vf_netdev = _get_vf_netdev(vf_addr)
    if not vf_netdev:
        print(f'ERROR: set_vf_channels: no netdev found for VF {vf_addr}')
        return False

    res = True
    message = ""
    for _ in range(5):
        command = ["/usr/sbin/ethtool", "-L", vf_netdev,
                   "combined", str(vf_channels)]
        sys.stdout.flush()
        res, message = execute_command(command)
        sys.stdout.flush()
        if res:
            print(f'sriov_vf_channels: {vf_channels} vf_addr: {vf_addr}'
                  f' netdev: {vf_netdev}')
            break
        time.sleep(1)

    if not res:
        print(f'ERROR: set_vf_channels: {vf_channels} vf_addr: {vf_addr}'
              f' netdev: {vf_netdev} msg: {message}')

    return res


def _read_int_from_file(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except (OSError, ValueError) as e:
        print(f"ERROR: failed to read '{path}': {e}")
        return None


def _write_int_to_file(path, value):
    """
    Write an integer to the specified file.
    """
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(str(value))
        return True
    except OSError as e:
        print(f"Error writing '{path}': {type(e).__name__}: {e}")
        return False


def _resolve_basename_of_symlink(path):
    """Return os.path.basename(os.path.realpath(path)) or None if missing."""
    if not os.path.exists(path) and not os.path.islink(path):
        return None
    try:
        return os.path.basename(os.path.realpath(path))
    except OSError:
        return None


def _list_vf_pci_addrs(pci_addr):
    """Return the VF PCI addresses of a PF, enumerated from sysfs virtfnN links."""
    base_path = os.path.join(SYS_BUS_PCI_DEVICES, pci_addr)
    try:
        entries = os.listdir(base_path)
    except OSError:
        return []
    vfs = []
    for entry in entries:
        if not entry.startswith("virtfn"):
            continue
        bdf = _resolve_basename_of_symlink(os.path.join(base_path, entry))
        if bdf:
            vfs.append(bdf)
    return vfs


def _driver_of_pci(bdf):
    """Return the driver bound to a PCI device, or None if unbound."""
    return _resolve_basename_of_symlink(
        os.path.join(SYS_BUS_PCI_DEVICES, bdf, "driver"))


def _iommu_group_of_pci(bdf):
    """Return the IOMMU group number (str) for a PCI device, or None."""
    return _resolve_basename_of_symlink(
        os.path.join(SYS_BUS_PCI_DEVICES, bdf, "iommu_group"))


def _vfio_node_in_use(group):
    """Return a short description of who holds /dev/vfio/<group> open, else None.

    Scans /proc/<pid>/fd for an open fd resolving to the vfio group node. Uses
    procfs only; no container-runtime or kubernetes calls.
    """
    node = os.path.join(DEV_VFIO, str(group))
    if not os.path.exists(node):
        return None
    try:
        node_real = os.path.realpath(node)
    except OSError:
        node_real = node
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        fd_dir = os.path.join("/proc", pid, "fd")
        try:
            fds = os.listdir(fd_dir)
        except OSError:
            continue
        for fd in fds:
            fpath = os.path.join(fd_dir, fd)
            try:
                dest = os.readlink(fpath)
            except OSError:
                continue
            if dest == node or os.path.realpath(fpath) == node_real:
                comm = ""
                try:
                    with open(os.path.join("/proc", pid, "comm"),
                              "r", encoding="utf-8") as f:
                        comm = f.read().strip()
                except OSError:
                    pass
                return f"pid={pid} comm={comm} fd={node}"
    return None


def _vfs_in_use(pci_addr):
    """Return a list of 'VF <bdf> (group N) held by ...' strings for VFs that are
    bound to vfio-pci AND currently held open. A non-empty list means resetting
    sriov_numvfs on this PF would block in the kernel.
    """
    in_use = []
    for bdf in _list_vf_pci_addrs(pci_addr):
        if _driver_of_pci(bdf) != DRIVER_VFIO:
            continue
        group = _iommu_group_of_pci(bdf)
        if group is None:
            continue
        holder = _vfio_node_in_use(group)
        if holder:
            in_use.append(f"VF {bdf} (group {group}) held by [{holder}]")
    return in_use


def _write_int_to_file_timed(path, value, timeout=SRIOV_WRITE_TIMEOUT):
    """Write an integer to a sysfs file with a hard timeout.

    The write runs in a forked child so a kernel block on sriov_numvfs cannot
    hang the manifest: if the child does not finish within 'timeout' seconds it
    is killed and the function returns False (fail fast). Returns True only when
    the child completed the write successfully.
    """
    try:
        pid = os.fork()
    except OSError as e:
        # Cannot fork: fall back to the plain write (best effort).
        print(f"WARNING: fork failed ({e}); writing '{path}' without timeout")
        return _write_int_to_file(path, value)

    if pid == 0:  # child
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(str(value))
            os._exit(0)
        except OSError:
            os._exit(1)

    # parent: poll for the child up to 'timeout' seconds.
    deadline = time.time() + timeout
    while time.time() < deadline:
        wpid, status = os.waitpid(pid, os.WNOHANG)
        if wpid == pid:
            if os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0:
                return True
            print(f"Error writing '{path}': child exited status {status}")
            return False
        time.sleep(0.05)

    # Timed out: the write is blocked (VF still held). Kill the child and fail.
    print(f"ERROR: timeout after {timeout}s writing {value} to '{path}'; "
          "the write is blocked (a VF is likely still held by userspace)")
    try:
        os.kill(pid, 9)
        os.waitpid(pid, 0)
    except OSError:
        pass
    return False


def _write_sriov_numvfs_safe(numvfs_path, num_vfs, pci_addr, label=None):
    """Safely set sriov_numvfs for a PF, failing fast instead of hanging.

    - If the current value already equals num_vfs, do nothing (success).
    - Otherwise refuse up front if any VF is bound to vfio-pci and held open.
    - Perform the required 0 -> num_vfs transition using time-bounded writes so
      a blocked write can never hang the manifest.

    Returns True on success (including no-op), False on refusal/timeout/error.
    """
    tag = label or pci_addr
    current = _read_int_from_file(numvfs_path)
    if current == num_vfs:
        print(f"PF {tag}: sriov_numvfs already set to {num_vfs}, skipping")
        return True

    in_use = _vfs_in_use(pci_addr)
    if in_use:
        print(f"ERROR: PF {tag}: refusing to change sriov_numvfs "
              f"{current} -> {num_vfs}; {len(in_use)} VF(s) in use by vfio-pci: " +
              "; ".join(in_use))
        return False

    # Kernel requires a reset to 0 before setting a new non-zero count. Both
    # writes are time-bounded; the teardown is the one that could block, but we
    # only reach it after confirming no VF is held open.
    if current not in (None, 0):
        if not _write_int_to_file_timed(numvfs_path, 0):
            print(f"ERROR: Failed to write 0 to '{numvfs_path}' for PF {tag}")
            return False
    if num_vfs > 0:
        if not _write_int_to_file_timed(numvfs_path, num_vfs):
            print(f"ERROR: Failed to write {num_vfs} to '{numvfs_path}' "
                  f"for PF {tag}")
            return False
    return True


def _get_pf_netdevs(pci_addr):
    """
    Return a list of net device names associated with a PCI function.
    """
    net_dir = f"/sys/bus/pci/devices/{pci_addr}/net"
    if not os.path.isdir(net_dir):
        return []

    devs = []
    for entry in os.listdir(net_dir):
        full = os.path.join(net_dir, entry)
        if os.path.isdir(full):
            devs.append(entry)
    return devs


def _iface_is_up(ifname):
    """
    Check if interface is UP by inspecting 'ip link show dev <ifname>'.

    The shell version did:
      ip link show dev "${port_name}" | grep -q "<.*\\bUP\\b.*>"
    """
    ok, output = execute_command(["ip", "link", "show", "dev", ifname])
    if not ok or not output:
        return False

    text = f" {output} "
    if " UP " in text or "<UP," in output or ",UP>" in output:
        return True
    return False


def _ensure_pf_netdevs_up(pci_addr, up_requirement):
    """
    Bring up PF netdevs if up_requirement is True.
    - iterate over /sys/bus/pci/devices/<addr>/net/*
    - ip link set dev <port> up
    - retry 10 times with 0.2s sleep
    """
    if not up_requirement:
        return True

    netdevs = _get_pf_netdevs(pci_addr)
    if not netdevs:
        return True

    for ifname in netdevs:
        if _iface_is_up(ifname):
            continue

        ok, msg = execute_command(["ip", "link", "set", "dev", ifname, "up"])
        if not ok:
            print(f"ERROR: Failed to set '{ifname}' up: {msg}")
            continue

        port_is_up = False
        for attempt in range(MAX_UP_RETRIES):
            if _iface_is_up(ifname):
                port_is_up = True
                break

            if attempt < MAX_UP_RETRIES - 1:
                time.sleep(UP_RETRY_INTERVAL)

        if not port_is_up:
            print("ERROR: Interface "
                    f"'{ifname}' did not go up in the allotted time")

    return True


def _get_app_cpu_list(cfg):
    """
    Return the sriov_config entry's 'application_cpu_list' as a cpulist
    string, or None if missing or invalid.
    """
    cpu_list = cfg.get('application_cpu_list')
    if cpu_list is None or cpu_list == '':
        return None
    if not isinstance(cpu_list, str):
        return None
    return cpu_list.strip().strip("'\"") or None


def _get_kernel_irqaffinity():
    """
    Return the 'irqaffinity=' cpulist from the kernel command line, or
    None if it is not set or cannot be read.

    sysinv sets irqaffinity to the host's application CPUs when the host
    has any (and to the platform CPUs otherwise), which are the CPUs it
    puts in 'application_cpu_list'. affine-platform.sh reads it the same
    way.
    """
    try:
        with open(PROC_CMDLINE, 'r') as f:
            cmdline = f.read()
    except OSError as e:
        print(f"WARNING: failed to read '{PROC_CMDLINE}': {e}")
        return None
    match = re.search(r'(?:^|\s)irqaffinity=([0-9,-]+)(?=\s|$)', cmdline)
    return match.group(1) if match else None


def _fill_missing_cpu_lists(*affinity_lists):
    """
    Set the kernel irqaffinity cpulist on PF/VF affinity entries that have
    no 'application_cpu_list'.

    Right after an upgrade, a host can boot the new release with
    hieradata generated by the previous release's sysinv, which does not
    provide 'application_cpu_list' (e.g. the controller upgraded first on
    a duplex system). The kernel command line already has the right
    CPUs in irqaffinity, so use those instead of leaving the IRQs where
    they are.

    Entries are updated in place. If irqaffinity is not available the
    entries are left unchanged and affine_pfs/affine_vfs skip them.
    """
    missing = [item for affinity_list in affinity_lists
               for item in affinity_list if not item.get('cpu_list')]
    if not missing:
        return
    cpu_list = _get_kernel_irqaffinity()
    if not cpu_list:
        return
    print(f"No application_cpu_list for {len(missing)} PF/VF entries, "
          f"using kernel irqaffinity={cpu_list}")
    for item in missing:
        item['cpu_list'] = cpu_list


def _get_pf_affinity_list(sriov_configs):
    """
    Return [{'pf_addr': str, 'cpu_list': str}] for each PF configured in
    sriov_config, using its 'addr' and 'application_cpu_list'.
    """
    pf_list = []
    if not sriov_configs or not isinstance(sriov_configs, dict):
        return pf_list
    for _name, cfg in sriov_configs.items():
        if not isinstance(cfg, dict):
            continue
        addr = (cfg.get("addr") or "").strip().strip("'\"")
        if addr:
            pf_list.append({'pf_addr': addr,
                            'cpu_list': _get_app_cpu_list(cfg)})
    return sorted(pf_list, key=lambda x: x['pf_addr'])


def _affinity_error_status(err):
    """
    Map an smp_affinity_list write error to a result status string.

    IRQ affinity is a tuning step, so errors that only concern the
    individual IRQ are reported as warnings and the IRQ keeps its current
    affinity:
      ENOSPC: the target CPUs have no free interrupt vectors left (many
              PFs/queues affined to a small application CPU set).
      ENOENT: the IRQ went away after it was listed (e.g. the driver
              re-requested its IRQs).
      EIO:    the kernel does not allow this IRQ's affinity to be changed
              from userspace (e.g. a managed IRQ).
    Any other error (e.g. EINVAL for an invalid or offline cpulist) is a
    failure.
    """
    err_no = getattr(err, "errno", None)
    if err_no == errno.ENOSPC:
        return f"warning: affinity not applied, no vectors available: {err}"
    if err_no == errno.ENOENT:
        return f"warning: affinity not applied, IRQ no longer exists: {err}"
    if err_no == errno.EIO:
        return f"warning: affinity not applied, IRQ not settable: {err}"
    return f"failed: {err}"


def affine_pci_irqs(pci_addr, cpu_list):
    """
    Affine every IRQ assigned to a PCI device to the given CPU list.
    """
    device_path = f"/sys/bus/pci/devices/{pci_addr}"
    if not os.path.isdir(device_path):
        raise FileNotFoundError(f"PCI device not found: {device_path}")

    irqs = _collect_irqs(device_path)
    results = {}

    for irq in sorted(irqs):
        affinity_path = f"/proc/irq/{irq}/smp_affinity_list"

        # Skip vectors that aren't actually wired up in /proc/irq.
        if not os.path.exists(affinity_path):
            continue

        try:
            with open(affinity_path, "w") as f:
                f.write(cpu_list)
            results[irq] = True
        except (OSError, IOError) as e:
            results[irq] = _affinity_error_status(e)

    return results


def _collect_irqs(device_path):
    """Gather all IRQs (legacy + MSI/MSI-X) used by a PCI device."""
    irqs = set()

    # Legacy / primary IRQ line.
    irq_file = os.path.join(device_path, "irq")
    if os.path.exists(irq_file):
        with open(irq_file) as f:
            irq = int(f.read().strip())
            if irq != 0:  # 0 means no legacy IRQ assigned
                irqs.add(irq)

    # MSI / MSI-X vectors.
    msi_dir = os.path.join(device_path, "msi_irqs")
    if os.path.isdir(msi_dir):
        for entry in os.listdir(msi_dir):
            if entry.isdigit():
                irqs.add(int(entry))

    return irqs


def affine_vf_irqs(vf_addr, cpu_list):
    """
    Affine the IRQs of a host-bound (iavf/ixgbevf/...) VF to cpu_list.

    VFs that are unbound or bound to vfio-pci (VM / DPDK) have no host
    netdev IRQs; their affinity is handled by the pci-irq-affinity-agent, so
    they are skipped. All other VF IRQs, including the mailbox vector, are
    affined to cpu_list.

    Must run AFTER the VF driver is bound and AFTER any 'ethtool -L', since
    changing the channel count frees and re-requests the IRQs (resetting
    their affinity).

    Returns:
        dict mapping irq -> True / error string, or None if the VF was
        skipped.
    """
    driver = _driver_of_pci(vf_addr)
    if driver in (None, DRIVER_VFIO):
        print(f"VF {vf_addr}: driver={driver}, no host IRQs to affine, skipping")
        return None

    device_path = f"{SYS_BUS_PCI_DEVICES}/{vf_addr}"
    if not os.path.isdir(device_path):
        print(f"ERROR: VF PCI device not found: {device_path}")
        return {}

    results = {}
    for irq in sorted(_collect_irqs(device_path)):
        affinity_path = f"/proc/irq/{irq}/smp_affinity_list"
        if not os.path.exists(affinity_path):
            continue
        try:
            with open(affinity_path, "w", encoding="utf-8") as f:
                f.write(cpu_list)
            results[irq] = True
        except OSError as e:
            results[irq] = _affinity_error_status(e)

    return results


def affine_vfs(vf_affinity_list):
    """
    Affine IRQs for each VF to its PF's application cpu list.

    Args:
        vf_affinity_list: list of {'vf_addr': str, 'cpu_list': str}.

    Returns False if any write failed. VFs with no cpu_list are skipped
    with a warning (not a failure).
    """
    ok = True
    for item in vf_affinity_list:
        vf_addr = item['vf_addr']
        cpu_list = item.get('cpu_list')
        if not cpu_list:
            print(f"WARNING: VF {vf_addr}: no application_cpu_list, "
                  "skipping IRQ affinity")
            continue
        results = affine_vf_irqs(vf_addr, cpu_list)
        if not results:
            continue
        for _irq, status in sorted(results.items()):
            if isinstance(status, str) and status.startswith("failed"):
                ok = False
    return ok


def affine_pfs(pf_affinity_list):
    """
    Affine IRQs for each PF to its application cpu list.

    Args:
        pf_affinity_list: list of {'pf_addr': str, 'cpu_list': str}.

    Returns False if any PF is missing or any write failed. PFs with no
    cpu_list are skipped with a warning (not a failure).
    """
    ok = True
    for item in pf_affinity_list:
        pci_addr = item['pf_addr']
        cpu_list = item.get('cpu_list')
        if not cpu_list:
            print(f"WARNING: PF {pci_addr}: no application_cpu_list, "
                  "skipping IRQ affinity")
            continue
        try:
            results = affine_pci_irqs(pci_addr, cpu_list)
        except FileNotFoundError as e:
            print(f"ERROR: PF {pci_addr}: {e}")
            ok = False
            continue
        for irq, status in sorted(results.items()):
            print(f"PF {pci_addr} IRQ {irq}: "
                  f"{'OK' if status is True else status}")
            if isinstance(status, str) and status.startswith("failed"):
                ok = False
    return ok


def _enable_sriov_for_pf(pci_addr, num_vfs, up_requirement, sriov_name=None):
    """
    Enable SR-IOV

    Args:
        pci_addr (str): PCI address, e.g., "0000:18:00.0".
        num_vfs (int): Desired number of VFs.
        up_requirement (bool): Whether to ensure the port is up first.
        sriov_name (str): Optional SR-IOV config name (e.g., 'fh0').

    Returns:
        bool: True on success, False on error.
    """
    if num_vfs is None or num_vfs <= 0:
        print(f"Skipping PF {pci_addr}: num_vfs={num_vfs} is not > 0")
        return True

    base_path = f"/sys/bus/pci/devices/{pci_addr}"
    vf_path = os.path.join(base_path, SRIOV_NUMVFS_FILE)

    current_vfs = _read_int_from_file(vf_path)
    if current_vfs == num_vfs:
        print(f"PF {pci_addr}: sriov_numvfs already set to {num_vfs}, skipping")
        return True

    if up_requirement:
        if not _ensure_pf_netdevs_up(pci_addr, up_requirement):
            print(f"ERROR: failed to ensure PF {pci_addr} netdevs are up")

    label = pci_addr
    if sriov_name:
        label = f"{pci_addr} ({sriov_name})"

    # Fail fast (and never hang) if a VF is bound to vfio-pci and held open.
    if not _write_sriov_numvfs_safe(vf_path, num_vfs, pci_addr, label=label):
        return False

    print(f"PF {label}: configured sriov_numvfs={num_vfs}")
    return True


def enable_sriov_from_configs(sriov_configs):
    """
    Enable SR-IOV for all PFs described in sriov_configs.

    sriov_configs: same dict used by get_sriov_entries().
    Expected keys per entry:
      - addr           (PCI address)
      - num_vfs        (int)
      - up_requirement (bool, optional)
    """
    result = True

    for name, cfg in sriov_configs.items():
        if not isinstance(cfg, dict):
            print("ERROR: sriov_enable: config for "
                    f"'{name}' must be a dictionary")
            result = False
            continue

        pci_addr = cfg.get("addr")
        num_vfs = cfg.get("num_vfs")
        up_req = cfg.get("up_requirement", False)

        if not pci_addr:
            print("ERROR: sriov_enable: missing 'addr' "
                    f"for '{name}' (PF PCI address required)")
            result = False
            continue

        if not _enable_sriov_for_pf(pci_addr, num_vfs, up_req, sriov_name=name):
            result = False

    return result


def enable_sriov_from_data(data):
    """
    Loads PF SR-IOV settings from parsed data and applies sriov_numvfs.
    Empty or missing configurations are valid.
    """
    if not data:
        return True

    if not isinstance(data, dict):
        print("Error: data is not a dictionary: "
                f"{type(data).__name__}")
        return False

    sriov_configs = data.get(
        "platform::network::interfaces::sriov::sriov_config", {}
    )

    if not sriov_configs:
        return True

    return enable_sriov_from_configs(sriov_configs)


def _collect_max_tx_rate(vf_details, port_name):
    """Return a max_tx_rate entry list (empty or single) for the given VF."""
    vfnumber = vf_details.get('vfnumber', None)
    max_tx_rate = vf_details.get('max_tx_rate', None)
    if vfnumber is not None and max_tx_rate is not None:
        return [{
            'port': port_name,
            'vfnumber': vfnumber,
            'max_tx_rate': max_tx_rate}]
    return []


def _collect_vf_channels(vf_details, vf_addr, driver):
    """Return a vf_channels entry list (empty or single) for the given VF."""
    vf_channels = vf_details.get('vf_channels', None)
    if vf_channels is not None:
        # Only set channels on VFs with a netdevice driver.
        # vfio-pci and unbound VFs don't expose a netdev.
        if driver != DRIVER_VFIO:
            return [{
                'vf_addr': vf_addr,
                'vf_channels': vf_channels,
                'driver': driver}]
    return []


def _collect_vf_affinity(vf_addr, driver, cpu_list):
    """Return a vf_affinity entry list (empty or single) for the given VF."""
    if driver != DRIVER_VFIO:
        return [{'vf_addr': vf_addr, 'cpu_list': cpu_list}]
    return []


def get_sriov_entries(sriov_configs):
    """
    Extracts VF addresses, max_tx_rate, and vf_channels settings from SR-IOV config.
    the VF addresses are grouped by driver, so each driver is loaded just once.

    Args:
        sriov_configs (dict): Dictionary of SR-IOV interface configurations.
                              It is the SR-IOV config from hieradata.
                              i.e:
                              .../puppet/<REL>/hieradata/controller-0.yaml

    Returns:
        tuple: (bool success/fail,
                (dict driver_to_addresses, list rate_limit_settings,
                 list vf_channels_settings, list vf_affinity_settings))
    """
    try:
        sriov_entries = defaultdict(list)
        max_tx_rate_list = []
        vf_channels_list = []
        vf_affinity_list = []

        if not isinstance(sriov_configs, dict):
            raise TypeError("sriov_configs must be a dictionary")

        for sriov_name, config_details in sriov_configs.items():
            if not isinstance(config_details, dict):
                raise TypeError(f"config_details for {sriov_name} must be a dictionary")

            # just get the necessary values
            sriov_if = {
                'num_vfs': config_details.get('num_vfs'),
                'port_name': config_details.get('port_name'),
                'vf_config': config_details.get('vf_config', {})
            }
            port_name = config_details.get('port_name')
            vf_config = sriov_if['vf_config']

            if not port_name:
                raise TypeError(f'port_name for {sriov_name} must not be empty')

            app_cpu_list = _get_app_cpu_list(config_details)

            if vf_config:
                if not isinstance(vf_config, dict):
                    raise TypeError(f'vf_config for {sriov_name} must be a dictionary')

                for vf_addr, vf_details in vf_config.items():

                    if not vf_addr:
                        raise TypeError(f'vf_addr for {sriov_name} must not be empty')

                    if vf_details and not isinstance(vf_details, dict):
                        raise TypeError(f'vf_details for {sriov_name} must be a dictionary')

                    driver = vf_details.get('driver')
                    if not driver or driver == 'null' or driver == 'undef':
                        driver = DRIVER_NONE

                    sriov_entries[driver].append(vf_addr)

                    max_tx_rate_list.extend(
                        _collect_max_tx_rate(vf_details, port_name))
                    vf_channels_list.extend(
                        _collect_vf_channels(vf_details, vf_addr, driver))
                    vf_affinity_list.extend(
                        _collect_vf_affinity(vf_addr, driver, app_cpu_list))

        return True, (sriov_entries, max_tx_rate_list, vf_channels_list,
                      vf_affinity_list)

    except (TypeError, ValueError) as e:
        print(f"Error: get_sriov_entries: {e}")
        return False, ([], [], [], [])


def _get_configured_pci_addrs(sriov_configs):
    """
    Extract the set of PCI addresses of PFs that are configured in sriov_config.
    """
    addrs = set()
    if not sriov_configs or not isinstance(sriov_configs, dict):
        return addrs
    for _name, cfg in sriov_configs.items():
        if isinstance(cfg, dict):
            addr = cfg.get("addr", "")
            if addr:
                addrs.add(addr.strip().strip("'\""))
    return addrs


def reset_orphaned_sriov_vfs(sriov_configs):
    """
    Detect PFs that have sriov_numvfs > 0 but are NOT in the current
    sriov_config, and reset them to 0.

    This handles the case where SR-IOV was removed from an interface
    but VFs still exist because the old ifupdown config ran at boot
    before puppet could reconfigure.

    Args:
        sriov_configs (dict): Current SR-IOV configuration from hieradata.

    Returns:
        bool: True if all resets succeeded (or nothing to reset), False on error.
    """
    configured_addrs = _get_configured_pci_addrs(sriov_configs)
    net_base = "/sys/class/net"
    result = True

    try:
        if not os.path.isdir(net_base):
            return True

        for ifname in os.listdir(net_base):
            numvfs_path = os.path.join(net_base, ifname, "device",
                                       SRIOV_NUMVFS_FILE)
            if not os.path.isfile(numvfs_path):
                continue

            current_vfs = _read_int_from_file(numvfs_path)
            if current_vfs is None or current_vfs <= 0:
                continue

            # Resolve the PCI address for this interface
            device_link = os.path.join(net_base, ifname, "device")
            try:
                pci_addr = os.path.basename(os.readlink(device_link))
            except OSError:
                continue

            if pci_addr in configured_addrs:
                continue

            # This PF has VFs but is not in the config - reset it.
            # Fail fast (and never hang) if a VF is bound to vfio-pci and
            # held open by userspace.
            print(f"Resetting orphaned SR-IOV VFs on PF {pci_addr} "
                  f"({ifname}): sriov_numvfs was {current_vfs}")
            if not _write_sriov_numvfs_safe(numvfs_path, 0, pci_addr,
                                            label=f"{pci_addr} ({ifname})"):
                print(f"ERROR: Failed to reset sriov_numvfs for "
                      f"PF {pci_addr} ({ifname})")
                result = False

    except OSError as e:
        print(f"ERROR: reset_orphaned_sriov_vfs: {e}")
        result = False

    return result


def parse_and_process_sriov_config(data):
    """
    Parses and applies SR-IOV VF configuration from provided data.

    Args:
        data (dict): Parsed content from a JSON or YAML configuration file.
                     It is the SR-IOV config from hieradata.
                     i.e:
                     /opt/platform/puppet/<REL>/hieradata/controller-0.yaml

    Returns:
        tuple: (bool success/fail, dict sriov_entries configured)
    """
    try:
        # empty is valid
        if not data:
            reset_orphaned_sriov_vfs({})
            return True, []

        if not isinstance(data, dict):
            print(f"Error: data is not a dictionary: {type(data).__name__}")
            return False, []

        sriov_configs = data.get('platform::network::interfaces::sriov::sriov_config', {})

        # Reset orphaned VFs before processing the new config
        reset_orphaned_sriov_vfs(sriov_configs)

        # empty is valid
        if not sriov_configs:
            return True, []

        ret, (sriov_entries, max_tx_rate_list, vf_channels_list,
              vf_affinity_list) = \
            get_sriov_entries(sriov_configs)
        if not ret:
            return False, []

        res = _apply_sriov_entries(sriov_configs, sriov_entries,
                                   max_tx_rate_list, vf_channels_list,
                                   vf_affinity_list)
        return res, sriov_entries

    except (KeyError, TypeError, ValueError) as e:
        print(f"Error: parsing SRIOV: {type(e).__name__}: {e}")
        return False, []


def _apply_sriov_entries(sriov_configs, sriov_entries, max_tx_rate_list,
                         vf_channels_list, vf_affinity_list):
    """
    Apply the SR-IOV settings extracted by get_sriov_entries().

    Returns:
        bool: True if all steps succeeded, False otherwise.
    """
    res = True
    for driver_name, addresses in sriov_entries.items():
        if sriov_bind(driver_name, addresses) is False:
            res = False

    for item in max_tx_rate_list:
        if set_max_tx_rate(item['port'],
                           item['vfnumber'],
                           item['max_tx_rate']) is False:
            res = False

    for item in vf_channels_list:
        if set_vf_channels(item['vf_addr'],
                           item['vf_channels']) is False:
            res = False

    pf_affinity_list = _get_pf_affinity_list(sriov_configs)
    _fill_missing_cpu_lists(pf_affinity_list, vf_affinity_list)

    if not affine_pfs(pf_affinity_list):
        res = False

    if not affine_vfs(vf_affinity_list):
        res = False

    return res


def _load_config_file(config_file):
    """
    Load JSON or YAML configuration file.
    """
    ext = os.path.splitext(config_file)[1].lower()

    try:
        with open(config_file, "r", encoding="utf-8") as f:
            if ext == ".json":
                data = json.load(f)
            elif ext == ".yaml":
                data = yaml.safe_load(f)
            else:
                print(
                    "Error: Unsupported file extension: "
                    f"{ext}. Use .json or .yaml"
                )
                sys.exit(1)
    except (json.JSONDecodeError, yaml.YAMLError, OSError) as e:
        print(
            "Error reading or parsing file: "
            f"{type(e).__name__}: {e}"
        )
        sys.exit(1)

    return data


def print_dpdk_status(context):
    """
    Print dpdk-devbind status for network devices.

    Args:
        context (str): Context label (e.g. 'enable', 'vfs')
    """
    command = [
        "/usr/share/starlingx/scripts/dpdk-devbind.py",
        "--status-dev", "net"
    ]

    ret, message = execute_command(command)

    print(f"\n=== sriov_vf_bind {context}: dpdk status ===")
    if ret:
        print(message)
    else:
        print(f"ERROR: Failed to get dpdk status:\n{message}")
    print(f"=== sriov_vf_bind {context}: end dpdk status ===\n")


def main():
    """
    Entry point of the script. Loads a configuration file,
    parses its SR-IOV config and applies driver bindings and
    VF rate settings, or enables SR-IOV on PFs when running
    in 'enable' mode.

    Usage:
      script.py <config-file.json|yaml>          # default: VFs
      script.py enable <config-file.json|yaml>   # PFs enable
    """
    if os.geteuid() != 0:
        print("Error: This script must be run as root.")
        sys.exit(1)

    if len(sys.argv) not in (2, 3):
        print(f"Usage: {sys.argv[0]} "
                "<config-file.json|yaml>\n"
                f"   or: {sys.argv[0]} enable <config-file.json|yaml>")
        sys.exit(1)

    if len(sys.argv) == 2:
        mode = "vfs"
        config_file = sys.argv[1]
    else:
        mode = sys.argv[1]
        config_file = sys.argv[2]

    if mode not in ("vfs", "enable"):
        print(f"Error: invalid mode '{mode}'. Use 'vfs' or 'enable'.")
        sys.exit(1)

    if not os.path.isfile(config_file):
        print(f"Error: File not found: {config_file}")
        sys.exit(1)

    data = _load_config_file(config_file)

    if mode == "enable":
        ok = enable_sriov_from_data(data)
        print_dpdk_status("enable")
        sys.exit(0 if ok else 1)

    ret, all_sriov_entries = parse_and_process_sriov_config(data)

    if not ret:
        sys.exit(1)

    if not all_sriov_entries:
        print("No SRIOV entries found.")

    print_dpdk_status("vfs")
    sys.exit(0)


if __name__ == "__main__":
    main()
