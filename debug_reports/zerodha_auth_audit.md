# Zerodha Authentication Audit

## Authentication Files

- analyze_zerodha_auth.py
- backend_v2\api\broker_mapper.py
- backend_v2\api\broker_router.py
- backend_v2\broker\zerodha\auth.py
- backend_v2\broker\zerodha\kite_client.py
- backend_v2\layer0\broker_validator.py
- backend_v2\layer9_execution\broker_router.py
- backend_v2\tests\priority6_failure\mock_broker.py
- backend_v2\tests\priority6_failure\test_broker_isolation.py
- backend_v2\tests\test_broker_compat.py
- backend_v2\tools\zerodha_auth_audit.py
- tools\zerodha_auth_audit.py

---

## KiteConnect

- analyze_zerodha_auth.py:9
  `"KiteConnect(": r"KiteConnect\s*\(",`
- backend_v2\broker\zerodha\auth.py:17
  `from kiteconnect import KiteConnect`
- backend_v2\broker\zerodha\auth.py:19
  `KiteConnect = None`
- backend_v2\broker\zerodha\auth.py:20
  `if KiteConnect is not None and settings.KITE_API_KEY:`
- backend_v2\broker\zerodha\auth.py:21
  `self.kite = KiteConnect(api_key=settings.KITE_API_KEY)`
- backend_v2\broker\zerodha\kite_client.py:14
  `from kiteconnect import KiteConnect`
- backend_v2\broker\zerodha\kite_client.py:19
  `self.kite = KiteConnect(api_key=settings.KITE_API_KEY)`
- backend_v2\layer1_market\market_feed.py:1
  `"""Market feed management via Zerodha KiteConnect WebSocket broker integration.`
- backend_v2\layer1_market\market_state.py:333
  `# These are special KiteConnect tokens for index subscriptions`
- backend_v2\tests\test_compat_adapter.py:261
  `monkeypatch.setattr(zerodha_auth, "KiteConnect", StubKiteClient)`
- backend_v2\tools\zerodha_auth_audit.py:10
  `- KiteConnect(...)`
- backend_v2\tools\zerodha_auth_audit.py:40
  `"KiteConnect",`
- tools\zerodha_auth_audit.py:10
  `- KiteConnect(...)`
- tools\zerodha_auth_audit.py:40
  `"KiteConnect",`

## login_url

- analyze_zerodha_auth.py:10
  `"login_url()": r"login_url\s*\(\s*\)",`
- backend_v2\api\broker_mapper.py:6
  `def map_login_url(login_url: str | None) -> dict[str, Any]:`
- backend_v2\api\broker_mapper.py:7
  `return {"login_url": login_url or ""}`
- backend_v2\api\broker_router.py:44
  `def zerodha_login_url(service: Any = Depends(get_broker_auth_service)) -> dict[str, Any]:`
- backend_v2\api\broker_router.py:46
  `login_url = _invoke_broker_method(service, "get_login_url")`
- backend_v2\api\broker_router.py:47
  `return broker_mapper.map_login_url(login_url)`
- backend_v2\broker\zerodha\auth.py:30
  `def get_login_url(self) -> str:`
- backend_v2\broker\zerodha\auth.py:33
  `return str(self.kite.login_url())`
- backend_v2\core\dependencies.py:25
  `def get_login_url(self) -> str:`
- backend_v2\tests\test_broker_compat.py:15
  `def get_login_url(self) -> str:`
- backend_v2\tests\test_broker_compat.py:16
  `self.calls.append("login_url")`
- backend_v2\tests\test_broker_compat.py:74
  `def test_login_url_without_registered_service_returns_fallback():`
- backend_v2\tests\test_broker_compat.py:81
  `assert "login_url" in response.json()`
- backend_v2\tests\test_broker_compat.py:82
  `assert isinstance(response.json()["login_url"], str)`
- backend_v2\tests\test_broker_compat.py:83
  `assert response.json()["login_url"].startswith("https://kite.zerodha.com/connect/login")`
- backend_v2\tests\test_broker_compat.py:84
  `assert "api_key=" in response.json()["login_url"]`
- backend_v2\tests\test_broker_compat.py:91
  `login_url = client.get("/api/v1/zerodha/login-url")`
- backend_v2\tests\test_broker_compat.py:92
  `assert login_url.status_code == 200`
- backend_v2\tests\test_broker_compat.py:93
  `assert login_url.json()["login_url"].startswith("https://")`
- backend_v2\tools\zerodha_auth_audit.py:11
  `- login_url()`
- backend_v2\tools\zerodha_auth_audit.py:41
  `"login_url",`
- tools\zerodha_auth_audit.py:11
  `- login_url()`
- tools\zerodha_auth_audit.py:41
  `"login_url",`

## generate_session

- analyze_zerodha_auth.py:11
  `"generate_session()": r"generate_session\s*\(",`
- backend_v2\api\broker_router.py:56
  `session_payload = _invoke_broker_method(service, "generate_session", token)`
- backend_v2\api\broker_router.py:66
  `session_payload = _invoke_broker_method(service, "generate_session", token)`
- backend_v2\broker\zerodha\auth.py:40
  `def generate_session(self, request_token: str) -> dict[str, Any]:`
- backend_v2\broker\zerodha\auth.py:46
  `session = self.kite.generate_session(request_token, api_secret=settings.KITE_API_SECRET)`
- backend_v2\core\dependencies.py:35
  `def generate_session(self, request_token: str) -> dict[str, Any]:`
- backend_v2\tests\test_broker_compat.py:19
  `def generate_session(self, request_token: str) -> dict:`
- backend_v2\tools\zerodha_auth_audit.py:12
  `- generate_session()`
- backend_v2\tools\zerodha_auth_audit.py:42
  `"generate_session",`
- tools\zerodha_auth_audit.py:12
  `- generate_session()`
- tools\zerodha_auth_audit.py:42
  `"generate_session",`

## request_token

- analyze_zerodha_auth.py:12
  `"request_token": r"request_token",`
- backend_v2\api\broker_router.py:53
  `def zerodha_callback(request_token: str | None = None, service: Any = Depends(get_broker_auth_service)) -> dict[str, Any]:`
- backend_v2\api\broker_router.py:55
  `token = request_token or ""`
- backend_v2\api\broker_router.py:63
  `def zerodha_callback_alias(request_token: str | None = None, service: Any = Depends(get_broker_auth_service)) -> dict[str, Any]:`
- backend_v2\api\broker_router.py:65
  `token = request_token or ""`
- backend_v2\broker\zerodha\auth.py:40
  `def generate_session(self, request_token: str) -> dict[str, Any]:`
- backend_v2\broker\zerodha\auth.py:41
  `if not request_token:`
- backend_v2\broker\zerodha\auth.py:42
  `return {"user_id": None, "access_token": None, "request_token": request_token}`
- backend_v2\broker\zerodha\auth.py:44
  `return {"user_id": None, "access_token": None, "request_token": request_token}`
- backend_v2\broker\zerodha\auth.py:46
  `session = self.kite.generate_session(request_token, api_secret=settings.KITE_API_SECRET)`
- backend_v2\broker\zerodha\auth.py:52
  `return {"user_id": None, "access_token": None, "request_token": request_token}`
- backend_v2\core\dependencies.py:35
  `def generate_session(self, request_token: str) -> dict[str, Any]:`
- backend_v2\core\dependencies.py:36
  `return {"user_id": None, "access_token": None, "request_token": request_token}`
- backend_v2\tests\test_broker_compat.py:19
  `def generate_session(self, request_token: str) -> dict:`
- backend_v2\tests\test_broker_compat.py:20
  `self.calls.append(("callback", request_token))`
- backend_v2\tests\test_broker_compat.py:123
  `callback = client.get("/api/v1/callback", params={"request_token": "abc123"})`
- backend_v2\tests\test_broker_compat.py:127
  `zerodha_callback = client.get("/api/v1/zerodha/callback", params={"request_token": "abc123"})`
- backend_v2\tests\test_compat_adapter.py:233
  `callback_response = client.get("/api/v1/callback", params={"request_token": "abc123"})`
- backend_v2\tests\test_compat_adapter.py:237
  `alias_response = client.get("/api/v1/zerodha/callback", params={"request_token": "abc123"})`
- backend_v2\tools\zerodha_auth_audit.py:13
  `- request_token`
- backend_v2\tools\zerodha_auth_audit.py:43
  `"request_token",`
- tools\backend_runtime_report.json:2053
  `"request_token": {`
- tools\backend_runtime_report.json:2140
  `"request_token": {`
- tools\zerodha_auth_audit.py:13
  `- request_token`
- tools\zerodha_auth_audit.py:43
  `"request_token",`

## redirect_uri

- analyze_zerodha_auth.py:13
  `"redirect_uri": r"redirect_uri",`
- backend_v2\tools\zerodha_auth_audit.py:14
  `- redirect_uri`
- backend_v2\tools\zerodha_auth_audit.py:44
  `"redirect_uri",`
- tools\zerodha_auth_audit.py:14
  `- redirect_uri`
- tools\zerodha_auth_audit.py:44
  `"redirect_uri",`

## api_key

- analyze_zerodha_auth.py:14
  `"api_key": r"api_key",`
- backend_v2\broker\zerodha\auth.py:21
  `self.kite = KiteConnect(api_key=settings.KITE_API_KEY)`
- backend_v2\broker\zerodha\auth.py:38
  `return f"https://kite.zerodha.com/connect/login?api_key={settings.KITE_API_KEY}&v=3"`
- backend_v2\broker\zerodha\kite_client.py:19
  `self.kite = KiteConnect(api_key=settings.KITE_API_KEY)`
- backend_v2\core\dependencies.py:30
  `return f"https://kite.zerodha.com/connect/login?api_key={settings.KITE_API_KEY}&v=3"`
- backend_v2\tests\test_broker_compat.py:17
  `return "https://kite.trade/connect/login?api_key=stub"`
- backend_v2\tests\test_broker_compat.py:84
  `assert "api_key=" in response.json()["login_url"]`
- backend_v2\tests\test_compat_adapter.py:251
  `def __init__(self, api_key=None):`
- backend_v2\tests\test_compat_adapter.py:252
  `self.api_key = api_key`
- backend_v2\tools\zerodha_auth_audit.py:15
  `- api_key`
- backend_v2\tools\zerodha_auth_audit.py:45
  `"api_key",`
- tools\zerodha_auth_audit.py:15
  `- api_key`
- tools\zerodha_auth_audit.py:45
  `"api_key",`

## api_secret

- analyze_zerodha_auth.py:15
  `"api_secret": r"api_secret",`
- backend_v2\broker\zerodha\auth.py:46
  `session = self.kite.generate_session(request_token, api_secret=settings.KITE_API_SECRET)`
- backend_v2\tools\zerodha_auth_audit.py:16
  `- api_secret`
- backend_v2\tools\zerodha_auth_audit.py:46
  `"api_secret",`
- tools\zerodha_auth_audit.py:16
  `- api_secret`
- tools\zerodha_auth_audit.py:46
  `"api_secret",`

## kite.trade

- backend_v2\tests\test_broker_compat.py:17
  `return "https://kite.trade/connect/login?api_key=stub"`
- backend_v2\tools\zerodha_auth_audit.py:47
  `"kite.trade",`
- tools\zerodha_auth_audit.py:47
  `"kite.trade",`

## kite.zerodha.com

- backend_v2\broker\zerodha\auth.py:38
  `return f"https://kite.zerodha.com/connect/login?api_key={settings.KITE_API_KEY}&v=3"`
- backend_v2\core\dependencies.py:30
  `return f"https://kite.zerodha.com/connect/login?api_key={settings.KITE_API_KEY}&v=3"`
- backend_v2\tests\test_broker_compat.py:83
  `assert response.json()["login_url"].startswith("https://kite.zerodha.com/connect/login")`
- backend_v2\tools\zerodha_auth_audit.py:48
  `"kite.zerodha.com",`
- tools\zerodha_auth_audit.py:48
  `"kite.zerodha.com",`

## access_token

- analyze_zerodha_auth.py:18
  `"access_token": r"access_token",`
- backend_v2\api\broker_mapper.py:43
  `logged_in = bool(data.get("access_token")) and bool(data.get("user_id"))`
- backend_v2\broker\zerodha\auth.py:23
  `access_token = session.get("access_token") or session.get("token")`
- backend_v2\broker\zerodha\auth.py:24
  `if access_token:`
- backend_v2\broker\zerodha\auth.py:26
  `self.kite.set_access_token(access_token)`
- backend_v2\broker\zerodha\auth.py:42
  `return {"user_id": None, "access_token": None, "request_token": request_token}`
- backend_v2\broker\zerodha\auth.py:44
  `return {"user_id": None, "access_token": None, "request_token": request_token}`
- backend_v2\broker\zerodha\auth.py:52
  `return {"user_id": None, "access_token": None, "request_token": request_token}`
- backend_v2\broker\zerodha\auth.py:56
  `logged_in = bool(session and (session.get("access_token") or session.get("token")))`
- backend_v2\broker\zerodha\kite_client.py:21
  `access_token = session.get("access_token") or session.get("token")`
- backend_v2\broker\zerodha\kite_client.py:22
  `if access_token:`
- backend_v2\broker\zerodha\kite_client.py:23
  `self.kite.set_access_token(access_token)`
- backend_v2\core\dependencies.py:36
  `return {"user_id": None, "access_token": None, "request_token": request_token}`
- backend_v2\layer1_market\market_feed.py:57
  `# Validate token early to avoid running ticker with invalid/expired access_token`
- backend_v2\layer1_market\market_feed.py:58
  `access_token = session.get("access_token")`
- backend_v2\layer1_market\market_feed.py:59
  `if not access_token:`
- backend_v2\layer1_market\market_feed.py:60
  `logger.error("❌ Zerodha session found but access_token missing/empty.")`
- backend_v2\layer1_market\market_feed.py:66
  `logger.debug("DEBUG: ACCESS_TOKEN present: %s", bool(access_token))`
- backend_v2\layer1_market\market_feed.py:70
  `# If it fails, the access_token is invalid/expired.`
- backend_v2\layer1_market\market_feed.py:84
  `self.ticker = KiteTicker(settings.KITE_API_KEY, access_token)`
- backend_v2\layer9_execution\execution_manager.py:280
  `token = session.get("access_token") or session.get("token")`
- backend_v2\layer9_execution\execution_manager.py:289
  `token = session.get("access_token") or session.get("token")`
- backend_v2\tests\test_broker_compat.py:21
  `return {"user_id": "stub-user", "access_token": "stub-token"}`
- backend_v2\tests\test_broker_compat.py:33
  `return {"access_token": "stub-token"}`
- backend_v2\tests\test_compat_adapter.py:247
  `def test_zerodha_auth_uses_session_access_token(monkeypatch):`
- backend_v2\tests\test_compat_adapter.py:253
  `self.access_token = None`
- backend_v2\tests\test_compat_adapter.py:255
  `def set_access_token(self, token):`
- backend_v2\tests\test_compat_adapter.py:256
  `self.access_token = token`
- backend_v2\tests\test_compat_adapter.py:262
  `monkeypatch.setattr(zerodha_auth.SessionManager, "load_session", lambda: {"access_token": "abc123"})`
- backend_v2\tests\test_compat_adapter.py:267
  `assert auth.kite.access_token == "abc123"`
- backend_v2\tests\test_compat_adapter.py:283
  `return {"access_token": "token", "user_id": "u1"}`
- backend_v2\tests\test_compat_adapter.py:295
  `assert manager.get_session()["access_token"] == "token"`
- backend_v2\tools\zerodha_auth_audit.py:49
  `"access_token",`
- backend_v2\tools\zerodha_auth_audit.py:50
  `"set_access_token",`
- tools\zerodha_auth_audit.py:49
  `"access_token",`
- tools\zerodha_auth_audit.py:50
  `"set_access_token",`

## set_access_token

- backend_v2\broker\zerodha\auth.py:26
  `self.kite.set_access_token(access_token)`
- backend_v2\broker\zerodha\kite_client.py:23
  `self.kite.set_access_token(access_token)`
- backend_v2\tests\test_compat_adapter.py:255
  `def set_access_token(self, token):`
- backend_v2\tools\zerodha_auth_audit.py:50
  `"set_access_token",`
- tools\zerodha_auth_audit.py:50
  `"set_access_token",`

---

## Login Routes

- /zerodha/login-url (backend_v2\api\broker_router.py)
- /zerodha/callback (backend_v2\api\broker_router.py)
- /zerodha/status (backend_v2\api\broker_router.py)
- /zerodha/logout (backend_v2\api\broker_router.py)
- /zerodha/profile (backend_v2\api\broker_router.py)
- /zerodha/margins (backend_v2\api\broker_router.py)
- /zerodha/positions (backend_v2\api\broker_router.py)
- /zerodha/holdings (backend_v2\api\broker_router.py)
- /zerodha/session (backend_v2\api\broker_router.py)

---

## Callback Routes

- /callback (backend_v2\api\broker_router.py)
- /zerodha/callback (backend_v2\api\broker_router.py)

---

## Missing Imports

- test_auto_execution.py imports `backend_v2.core.lifecycle_manager` (NOT FOUND)
- backend_v2\api\dashboard_router.py imports `backend_v2.VERSION_INFO` (NOT FOUND)

---

## Summary

- Authentication files: 12
- Login routes: 9
- Callback routes: 2
- Missing imports: 2