# mitm-linux

The all-Linux counterpart of [mitm](../mitm): a lean waterway derivative for ARP man-in-the-middle testing on the ICS segment, with the Windows OPC server replaced by the Linux OPC UA gateway from [waterway-linux](../waterway-linux). It keeps `mitm`'s node set, names, addressing and attack, wires the attack into the scenario and adds an optional blue-team node. It runs on x86-64 or arm64:

| File | Host |
| --- | --- |
| `mitm-topology.yaml` (topology `mitm-linux`) | x86-64 |
| `mitm-topology-arm64.yaml` (topology `mitm-linux-arm64`) | arm64 |
| `mitm-scenario.yaml` (scenario `mitm-linux`) | both |

As in waterway-linux, the two topology files differ only in each node's arch settings and image names (see [waterway-linux](../waterway-linux/README.md#what-the-arm64-file-changes)), and `tools/check_arch_variants.py` enforces it.

## Nodes

| Host | x86-64 image | arm64 image | Address | Role |
| --- | --- | --- | --- | --- |
| `simulink-provider` | `bennu.qc2` | `bennu-arm64.qc2` | MGMT 172.16.1.2 | Simulink provider driving ferrofire (`ferrofire-simulinksolver`) |
| `opc` | `opc-amd64.qc2` | `opc-arm64.qc2` | SCADA 10.1.2.50 | Modbus master polling rtu-1/rtu-2, OPC UA server |
| `rtu-1`, `rtu-2` | `bennu.qc2` | `bennu-arm64.qc2` | ICS 10.1.1.101 / .102 | SCEPTRE RTUs (Modbus 502) |
| `router` | `minirouter.qc2` | `minirouter-arm64.qc2` | ICS 10.1.1.1 | ICS/SCADA/MGMT router |
| `kali` | `kali.qc2` | `kali-arm64.qc2` | ICS 10.1.1.200 | attacker; ettercap |
| `blue` | `kali-purple.qc2` | `kali-purple-arm64.qc2` | MGMT 172.16.1.250, second NIC `capture` on VLAN `MIRROR` (placeholder 192.0.2.250/24; phenix requires an address) | Kali Purple blue team; optional |

The arm64 `kali-purple-arm64.qc2` carries Malcolm (Zeek, Suricata, Arkime) and needs 24 GiB and an 80 GiB disk. The x86-64 `kali-purple.qc2` from [sceptre-phenix-images](https://github.com/sandialabs/sceptre-phenix-images) carries whatever that repository's `kali-purple` target installs. Delete the `blue` node from the topology if you do not have the image. Its capture NIC (eth1) only sees traffic if you mirror the experiment's OVS ports to it, for example with an `ovs-vsctl` mirror on the `phenix` bridge selecting the ICS/SCADA taps and outputting to blue's second tap.

## Attack

`mitm-scenario.yaml` has the `sceptre` app plus a `scorch` app with two components and two runs:

- `ettercap` on `kali` (`iface: eth0`, the guest's NIC name; `IF0` is only phenix's label): `ettercap -Tq -i eth0 -M arp /10.1.1.101// /10.1.1.1//`, poisoning `rtu-1` <-> `router`.
- `mitm-capture`: tcpdump on `kali`, `tcp port 502`.
- run `mitm-start` starts both, `mitm-stop` stops them, so the attack can be observed in between.

On an arm64 host, use `mitm-topology-arm64.yaml` and `-t mitm-linux-arm64`:

```
cp -r mitm-linux /phenix/topologies/.
phenix config create /phenix/topologies/mitm-linux/mitm-topology.yaml
phenix config create /phenix/topologies/mitm-linux/mitm-scenario.yaml
phenix exp create mitm-linux -t mitm-linux -s mitm-linux
phenix exp start mitm-linux
phenix experiment scorch mitm-linux -r 0     # mitm-start
phenix experiment scorch mitm-linux -r 1     # mitm-stop, collects the pcap
```

## Prerequisites

Same as [waterway-linux](../waterway-linux/README.md#prerequisites), plus the `kali` image (and `kali-purple` for `blue`) for the host's arch, and ferrofire's solver copied to `/phenix/topologies/mitm-linux/injects/ferrofire-simulinksolver`. This directory has no dependency on the `mitm/` or `waterway-linux/` checkouts.
