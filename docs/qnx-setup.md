# QNX 8.0 setup (user steps required)
Status: **performed 2026-12-15** on an Azure VM (Ubuntu 22.04, KVM). Verified commands: `qnxsoftwarecenter_clt -myqnx.user .. -myqnx.password .. -installBaseline com.qnx.qnx800 -destination ~/qnx800`, then `-installPackage com.qnx.qnx800.quickstart.qemu -destination ~/qnx800`; unpack with `unpack_qemu_image.sh`; boot with `mkqnximage --run` (blank the graphics snippet `local/snippets/qemu_options.custom` and `output/build/qemu_options` on a headless host). Guest reaches host at 192.168.122.1 over libvirt `virbr0`; fetch the binary in the guest with `curl`. Details: evidence/qnx/qnx-run-2026-12-15.md. Original steps: These steps need your authenticated myQNX session and license acceptance; the agent cannot do them.
1. Sign in at https://qnx.com/products/qnx-everywhere/ , accept the non-commercial terms, activate the license. Confirm hackathon use is permitted.
2. Install QNX Software Center from https://www.qnx.com/download/group.html?programid=29178 (x86-64 Linux host).
3. In Software Center install SDP 8.0 and the QEMU quick-start image (documented id `com.qnx.qnx800.quickstart.qemu`; verify it exists).
4. `source <install>/qnxsdp-env.sh`; check `qcc -V`; `export QNX_VARIANT=<x86_64 variant listed>`.
5. Boot per the package README / `mkqnximage --help` (use only syntax the installed tool documents). Verify `uname -a`, `ifconfig`, guest->host reachability. Install `qemu-system-x86` on this host first.
6. `qnx/scripts/build_qnx.sh`, then set `SENTINEL_QNX_SSH`, `SENTINEL_HOST_ADDR`, run `deploy_qnx.sh`, `run_qnx.sh critical`, `collect_qnx_evidence.sh`.
The backend binds 127.0.0.1 by default; set `SENTINEL_TCP_HOST` to the verified host-side interface or use QEMU forwarding, never a public interface.
