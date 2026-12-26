# How API keys are protected

- API keys are migrated from `.env` into `.secrets.dat`, where Windows DPAPI protects the values for the current Windows account.
- `.env` and `.secrets.dat` are excluded from Git.
- `config/settings.py` is the single place that reads provider credentials.
- Keys are never shown in the UI, logged, hardcoded, or stored in SQLite.
- OpenWeather sends its key as an API parameter over HTTPS; NVIDIA sends its key as a Bearer header over HTTPS.
- Raw request exceptions are not displayed because provider URLs or headers can contain credentials.
- DPAPI is strong against casual and cross-user inspection, but does not protect against malware running as the same Windows account or a determined local attacker.
- A public desktop app cannot safely hide provider credentials. For maximum protection, route provider calls through a backend and keep provider keys on the server.
- Place search rejects emoji, control, and invisible formatting characters; displayed API text is rendered as plain text.
- The app does not make its source or local data immutable against the same Windows account or an administrator. A signed installer installed in an administrator-managed directory and server-owned sensitive data are needed for stronger tamper resistance.
