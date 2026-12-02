# waterway-linux

The [waterway](../waterway) lock model with every Windows guest replaced by Linux software, so it runs without Windows images or licenses, on x86-64 or arm64 hosts. The physics, RTUs, router and addressing are the same as `waterway`; everything is static YAML plus injects.

The experiment is the same on both architectures. The two topology files differ only in each node's arch settings and image names, and `tools/check_arch_variants.py` (a prek hook) fails if anything else drifts:

| File | Host |
| --- | --- |
| `waterway-topology.yaml` (topology `waterway-linux`) | x86-64 |
| `waterway-topology-arm64.yaml` (topology `waterway-linux-arm64`) | arm64, for example an Apple Silicon Mac running Linux KVM guests under nested virtualization |
| `waterway-scenario.yaml` (scenario `waterway-linux`) | both |

## Linux replacements for the Windows roles

| Host | `waterway` | Here | x86-64 image | arm64 image |
| --- | --- | --- | --- | --- |
| `waterway-provider` | bennu + Simulink-generated `simulinksolver` (x86-64 binary) | bennu-simulink-provider + ferrofire's solver (`ferrofire-simulinksolver`) | `bennu.qc2` | `bennu-arm64.qc2` |
| `rtu-1`, `rtu-2` | bennu field device | same; `rtu-1` also carries a `boat` device for the HMI's boat position | `bennu.qc2` | `bennu-arm64.qc2` |
| `opc` | Kepware OPC TOP Server | Python gateway: Modbus master (pymodbus) to an OPC UA server on `10.1.2.50:4840` (asyncua), configured by `injects/opc_gateway.json` | `opc-amd64.qc2` | `opc-arm64.qc2` |
| `historian` | Wonderware | InfluxDB 2 + Telegraf (OPC UA input), `injects/telegraf.conf`, `injects/influx-setup.sh` | `historian-amd64.qc2` | `historian-arm64.qc2` |
| `scada-server` | mySCADA | FUXA with an OPC UA client device, `injects/fuxa_project.json` (HTTP 1881) | `scada-amd64.qc2` | `scada-arm64.qc2` |
| `hmi` | Win7 mySCADA HMI | xfce autologin, Firefox kiosk on `http://10.1.2.71:1881/` | `hmi-amd64.qc2` | `hmi-arm64.qc2` |
| `engineer-workstation` | Win7 | xfce plus brash terminals; `injects/rtus.txt` lists the RTUs | `engineer-amd64.qc2` | `engineer-arm64.qc2` |
| `router` | minirouter | same | `minirouter.qc2` | `minirouter-arm64.qc2` |

## What the arm64 file changes

phenix's node defaults (Broadwell CPU, the `pc` machine, `-vga qxl`, minimega's `usb-bus.0` tablet) are x86-only, so every arm64 node sets:

```yaml
hardware:
  cpu: host
  drives:
  - image: <role>-arm64.qc2
    interface: virtio
    inject_partition: 2         # images are GPT with an ESP; the root fs is partition 2
advanced:
  machine: virt
  vga: virtio
  qemu-append: -bios /usr/share/AAVMF/AAVMF_CODE.fd   # UEFI firmware; replaces phenix's "-vga qxl"
overrides:
  bus=usb-bus.0: bus=xhci.0
```

GUI nodes (`hmi`, `engineer-workstation`) also append `-device virtio-gpu-pci -device usb-kbd,bus=xhci.0`: `virt` has no VGA, so without a GPU the console is black and has no keyboard.

## Prerequisites

- Both: ferrofire's solver at `/phenix/topologies/waterway-linux/injects/ferrofire-simulinksolver` (not included, it is a binary). It is not MATLAB/Simulink: [ferrofire](https://github.com/adamsrnmsu/ferrofire) is a Rust reimplementation of the waterway lock model that talks to the stock `bennu-simulink-provider` over the same shared-memory and semaphore interface as the Simulink-generated `simulinksolver` in `waterway/`. Use the release build for the host's arch (`x86_64-linux-gnu` or `aarch64-linux-gnu`) and keep a file name ending in `simulinksolver`, since ferrofire picks its solver mode from its name.
- Both: a sceptre app with the waterway `boat` device type.
- x86-64: `bennu.qc2` and `minirouter.qc2` from [sceptre-phenix-images](https://github.com/sandialabs/sceptre-phenix-images). This repository has no recipes for the five Linux role images; they come from the recipes in [phenix-waterway-range](https://github.com/adamsrnmsu/phenix-waterway-range) (`images/recipes/*.env`, `images/build.sh <name>`), which build arm64 by default and amd64 with `ARCH=amd64` and an x86 mirror in the recipe.
- arm64: minimega with `qemu-system-aarch64` and the AAVMF firmware (`/usr/share/AAVMF/AAVMF_CODE.fd`), and a phenix that supports the `advanced`, `overrides` and `inject_partition` node fields. minimega starts guests with `-vga <type>`, which `virt` ignores; the `kvm` binary minimega runs also needs to be a `qemu-system-aarch64` launcher that supplies `-M virt` (aarch64 has no default machine). All images come from the phenix-waterway-range recipes.

## Run

The YAML paths assume the directory is installed at `/phenix/topologies/waterway-linux`. On an arm64 host, use `waterway-topology-arm64.yaml` and `-t waterway-linux-arm64`:

```
cp -r waterway-linux /phenix/topologies/.
phenix config create /phenix/topologies/waterway-linux/waterway-topology.yaml
phenix config create /phenix/topologies/waterway-linux/waterway-scenario.yaml
phenix exp create waterway-linux -t waterway-linux -s waterway-linux
phenix exp start waterway-linux
```

The HMI is served on `http://10.1.2.71:1881/` (SCADA VLAN) and shown full-screen on the `hmi` VM.

## Notes

- Lab defaults only: InfluxDB admin password `waterway-admin-pass`, token `waterway-historian-token` (`injects/influx-setup.sh`, `injects/telegraf.conf`).
- Direction points (`*.direction`, -1 for the return leg) cannot carry the -1 through Modbus: the sceptre app's `waterway` infrastructure scales the RTUs' registers over 0 to 1000, and the gateway decodes over the same range. Same as `waterway` with Kepware; fixing it means a signed range in the sceptre app's `waterway` infrastructure, not a change here.
- Addressing matches `waterway`: ICS `10.1.1.0/24`, SCADA `10.1.2.0/24`, MGMT `172.16.0.0/16`.
