# Dispatcharr proxy config differences

Read-only comparison of `dispatcharr-export/opt/dispatcharr/apps/proxy/config.py` with `Dispatcharr/apps/proxy/config.py` found production-only changes:

| Setting | Production export | Local fork |
| --- | ---: | ---: |
| `STABLE_CONNECTION_THRESHOLD` | 30 seconds | 1800 seconds |
| `NEW_CLIENT_BEHIND_SECONDS` | 6 seconds | 5 seconds |
| fallback `new_client_behind_seconds` | 6 | 5 |
| `experimental_ingest_buffer` fallback | `True` | absent |
| `init_min_buffer_seconds` fallback | 2 | absent |
| `init_buffer_max_wait_seconds` fallback | 3 | absent |
| Init buffer constants/getters | present in production | absent in fork |

`dispatcharr-config-production.patch` is a compact recovery note for the value/fallback differences and getter-related setting names. It intentionally does not duplicate the full file or all surrounding implementation. Reconcile against the exact upstream revision before applying; this file is documentation, not an instruction to modify the fork.
