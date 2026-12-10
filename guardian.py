
import time

import yaml

from datetime import datetime

from netmiko import ConnectHandler



with open("/root/Lab14-071/desired_state.yaml") as f:

    desired = yaml.safe_load(f)



with open("/root/Lab14-071/inventory.yaml") as f:

    inv = yaml.safe_load(f)



npm = str(desired.get("npm_xyz", "071"))

syslog_ip = str(desired.get("syslog_server", "192.168.1.1"))

loop_name = desired["router_policy"]["loopback"]["name"]

loop_ip = desired["router_policy"]["loopback"]["ip"]

vlan_id = str(desired["switch_policy"]["critical_vlan"]["id"])

vlan_name = str(desired["switch_policy"]["critical_vlan"]["name"])

interval = int(desired.get("lab14", {}).get("poll_interval", 15))



common_vars = inv.get("all", {}).get("vars", {})

username = common_vars.get("ansible_user", "lili")

password = common_vars.get("ansible_ssh_pass", "lili123")

secret = common_vars.get("ansible_become_pass", password)



groups = inv.get("all", {}).get("children", {})

routers = groups.get("routers", {}).get("hosts", {})

switches = groups.get("switches", {}).get("hosts", {})



def check_device(name, host_ip, role):

    dev = {

        "device_type": "cisco_ios",

        "host": host_ip,

        "username": username,

        "password": password,

        "secret": secret,

    }

    results = []

    conn = ConnectHandler(**dev)

    conn.enable()



    run_cfg = conn.send_command("show running-config")

    expected_hostname = f"{name}-{npm}"

    if f"hostname {expected_hostname}" in run_cfg:

        results.append(f"[OK] {name:<5} GS-01 hostname")

    else:

        results.append(f"[DRIFT] {name:<5} GS-01 hostname")



    if f"logging host {syslog_ip}" in run_cfg or f"logging {syslog_ip}" in run_cfg:

        results.append(f"[OK] {name:<5} GS-02 syslog")

    else:

        results.append(f"[DRIFT] {name:<5} GS-02 syslog")



    if role == "router":

        lo_out = conn.send_command(f"show running-config interface {loop_name}")

        if loop_name in lo_out and loop_ip in lo_out:

            results.append(f"[OK] {name:<5} GS-03 {loop_name}")

        else:

            results.append(f"[DRIFT] {name:<5} GS-03 {loop_name}")

    else:

        vlan_out = conn.send_command(f"show vlan id {vlan_id}")

        if vlan_id in vlan_out and vlan_name in vlan_out:

            results.append(f"[OK] {name:<5} GS-04 VLAN {vlan_id}")

        else:

            results.append(f"[DRIFT] {name:<5} GS-04 VLAN {vlan_id}")



    conn.disconnect()

    return results



for cycle in range(1, 3):

    start_t = time.time()

    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print(f"[{ts}] === cycle {cycle} ===")

    total_devices = 0



    for h_name, h_info in routers.items():

        total_devices += 1

        for line in check_device(h_name, h_info["ansible_host"], "router"):

            print(line)



    for h_name, h_info in switches.items():

        total_devices += 1

        for line in check_device(h_name, h_info["ansible_host"], "switch"):

            print(line)



    elapsed = time.time() - start_t

    print(f"polled {total_devices} devices in {elapsed:.2f}s")

    if cycle < 2:

        time.sleep(interval)

