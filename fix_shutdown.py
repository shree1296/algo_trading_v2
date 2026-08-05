"""Fix _wait_for_shutdown to not rely on app_lifecycle.shutdown_event."""

path = 'backend_v2/launch.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix remaining emoji
content = content.replace('\U0001fa9a Health URL:', '[HEALTH] Health URL:')

# Fix _wait_for_shutdown to only check server.should_exit
old = """def _wait_for_shutdown(server: uvicorn.Server) -> None:
    \"\"\"Block until FastAPI/uvicorn should exit.

    Ensures that when lifecycle shutdown is requested (e.g., Ctrl+C),
    uvicorn's server thread is also signaled to exit promptly.
    \"\"\"
    while not server.should_exit and not app_lifecycle.shutdown_event.is_set():
        time.sleep(0.2)

    # If we woke up because shutdown was requested, force uvicorn exit.
    if app_lifecycle.shutdown_event.is_set():
        try:
            server.should_exit = True
            server.force_exit = True
        except Exception:
            pass"""

new = """def _wait_for_shutdown(server: uvicorn.Server) -> None:
    \"\"\"Block until uvicorn server should exit (e.g., Ctrl+C).

    Only checks server.should_exit to avoid false wakeups from
    lifespan's finally block calling app_lifecycle.shutdown().
    \"\"\"
    while not server.should_exit:
        time.sleep(0.2)"""

if old in content:
    content = content.replace(old, new)
    print('Fixed _wait_for_shutdown()')
else:
    print('WARNING: Could not find exact match')
    idx = content.find('def _wait_for_shutdown')
    if idx >= 0:
        print(content[idx:idx+700])

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Done')
