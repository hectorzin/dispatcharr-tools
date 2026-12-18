import os
import json
import time
from pathlib import Path

from apps.channels.models import Channel
from core.utils import RedisClient
from apps.proxy.live_proxy.redis_keys import RedisKeys

GRACE = 120
STATE = Path("/var/lib/dispatcharr-watchdog/state.json")
MODE = os.environ.get("WATCHDOG_MODE", "observe")

redis = RedisClient.get_client()

if redis is None:
    raise RuntimeError("Redis no disponible")

def text(value):
    if isinstance(value, bytes):
        return value.decode()
    return str(value) if value is not None else None

def log(message):
    print(message, flush=True)

def read_state():
    try:
        return json.loads(STATE.read_text())
    except FileNotFoundError:
        return {}

def save_state(data):
    temporary = STATE.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2))
    temporary.replace(STATE)

def activity(channel):
    uuid = str(channel.uuid)

    for name in (
        "channel_metadata",
        "channel_owner",
        "clients",
        "last_data",
    ):
        method = getattr(RedisKeys, name)
        if redis.exists(method(uuid)):
            return name

    prefix = f"live:channel:{uuid}:"

    for raw in redis.scan_iter(match=prefix + "*"):
        key = text(raw)
        suffix = key[len(prefix):]

        if (
            suffix in ("input_buffer:index", "output_buffer:index")
            or suffix.endswith(":buffer:index")
        ):
            continue

        return suffix

    return None


def release_orphan(channel, stream_id, profile_id):
    channel_key = f"channel_stream:{channel.id}"
    stream_key = f"stream_profile:{stream_id}"
    counter_key = f"profile_connections:{profile_id}"

    if activity(channel):
        return False, "actividad detectada"

    if text(redis.get(channel_key)) != stream_id:
        return False, "asignacion modificada"

    if text(redis.get(stream_key)) != profile_id:
        return False, "perfil modificado"

    if text(redis.get(counter_key)) != "1":
        return False, "contador inesperado"

    for raw in redis.scan_iter(match="channel_stream:*"):
        other_key = text(raw)
        if other_key != channel_key:
            if text(redis.get(other_key)) == stream_id:
                return False, "stream compartido"

    for raw in redis.scan_iter(match="stream_profile:*"):
        other_key = text(raw)
        if other_key != stream_key:
            if text(redis.get(other_key)) == profile_id:
                return False, "perfil utilizado por otra reserva"

    for raw in redis.scan_iter(match="*vod*"):
        key = text(raw).lower()
        if any(word in key for word in (
            "connection", "reservation", "slot"
        )):
            return False, "posible reserva VOD"

    time.sleep(2)

    if activity(channel):
        return False, "actividad durante comprobacion final"

    if text(redis.get(channel_key)) != stream_id:
        return False, "stream cambiado durante comprobacion"

    if text(redis.get(stream_key)) != profile_id:
        return False, "perfil cambiado durante comprobacion"

    if text(redis.get(counter_key)) != "1":
        return False, "contador cambiado durante comprobacion"

    result = channel.release_stream()

    remaining = text(redis.get(counter_key))

    if result and remaining == "0":
        return True, "reserva liberada correctamente"

    return False, f"resultado={result}, contador={remaining}"

now = time.time()
previous = read_state()
current = {}

active = 0
suspects = 0
unknown = 0

log(f"Watchdog iniciado. Modo={MODE}")

for raw_key in redis.scan_iter(match="channel_stream:*"):
    key = text(raw_key)

    try:
        channel_id = int(key.split(":")[-1])
        stream_id = text(redis.get(key))

        if not stream_id:
            continue

        profile_id = text(
            redis.get(f"stream_profile:{stream_id}")
        )

        if not profile_id:
            log(f"IGNORADO canal={channel_id}: sin perfil asociado")
            unknown += 1
            continue

        channel = Channel.objects.filter(
            pk=channel_id
        ).first()

        if channel is None:
            log(f"IGNORADO canal={channel_id}: no existe en BD")
            unknown += 1
            continue

        reason = activity(channel)

        if reason:
            active += 1
            log(
                f"PROTEGIDO canal={channel.name} "
                f"perfil={profile_id} actividad={reason}"
            )
            continue

        fingerprint = (
            f"{channel_id}:{stream_id}:{profile_id}"
        )

        first_seen = previous.get(fingerprint, now)
        elapsed = max(0, int(now - first_seen))

        current[fingerprint] = first_seen
        suspects += 1

        counter = text(
            redis.get(f"profile_connections:{profile_id}")
        )

        status = (
            "HUERFANO CANDIDATO"
            if elapsed >= GRACE
            else "EN OBSERVACION"
        )

        log(
            f"{status}: canal={channel.name} "
            f"id={channel_id} stream={stream_id} "
            f"perfil={profile_id} contador={counter} "
            f"sin_actividad_observada={elapsed}s"
        )


        if MODE == "release" and elapsed >= GRACE:
            released, detail = release_orphan(
                channel, stream_id, profile_id
            )

            if released:
                current.pop(fingerprint, None)
                log(
                    f"LIBERADO: canal={channel.name} "
                    f"stream={stream_id} perfil={profile_id} "
                    f"detalle={detail}"
                )
            else:
                log(
                    f"NO LIBERADO: canal={channel.name} "
                    f"perfil={profile_id} motivo={detail}"
                )

    except Exception as exc:
        log(f"ERROR {key}: {type(exc).__name__}: {exc}")
        unknown += 1

save_state(current)

log(
    f"RESUMEN: protegidos={active} "
    f"sospechosos={suspects} "
    f"ignorados={unknown}"
)
