"""Select complete credential pairs without ever logging or persisting their values."""
import os

def credential_pair(service, env=None):
    env=os.environ if env is None else env
    # Preserve the established MRV processing identity; do not mix half pairs.
    prefixes=("COPERNICUS","CDSE")
    if service=="openeo":prefixes=("CDSE_OPENEO",*prefixes)
    elif service!="sentinel_hub":raise ValueError("Unsupported credential service")
    for prefix in prefixes:
        client,secret=env.get(prefix+"_CLIENT_ID"),env.get(prefix+"_CLIENT_SECRET")
        if client and secret:return prefix,client,secret
    return None
