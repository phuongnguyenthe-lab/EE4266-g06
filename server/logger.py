import time
import json
import paho.mqtt.client as mqtt

BROKER_HOST = "192.168.137.1"
BROKER_PORT = 1883
TOPIC = "ee4266/g06/#"
LOG_FILE = "server/m1_raw_log.jsonl"

def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"[LOGGER] Connected: rc={reason_code}")
    client.subscribe(TOPIC, qos=2)

def on_subscribe(client, userdata, mid, granted_qos, properties=None):
    print(f"[LOGGER] SUBACK granted_qos={granted_qos}")

def on_message(client, userdata, msg):
    t_recv = int(time.time() * 1000)
    record = {
        "t_recv_ms": t_recv,
        "topic": msg.topic,
        "qos": msg.qos,
        "dup": bool(msg.dup),
        "retain": bool(msg.retain),
        "payload": msg.payload.decode("utf-8", errors="replace"),
    }
    line = json.dumps(record, ensure_ascii=False)
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

if hasattr(mqtt, "CallbackAPIVersion"):
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="ee4266-g06-logger",
        protocol=mqtt.MQTTv311,
        clean_session=False,
    )
else:
    client = mqtt.Client(
        client_id="ee4266-g06-logger",
        protocol=mqtt.MQTTv311,
        clean_session=False,
    )

client.on_connect = on_connect
client.on_subscribe = on_subscribe
client.on_message = on_message

client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
client.loop_forever()