# Read the raw data points (DPs) from a Tuya device on the LAN.
# Fill in your own device ID, IP and local key (never commit real values).
import tinytuya
d = tinytuya.OutletDevice("DEVICE_ID", "DEVICE_IP", "LOCAL_KEY")
d.set_version(3.4)          # protocol version reported for this unit
print(d.status())           # e.g. {'dps': {'1': True, '2': 20, '3': 24, '4': 'cold', ...}}
