## Cursor Cloud specific instructions

- This repo is a single Python CLI Snake game (`cli_snake.py`); there are no database, web, cache, queue, or Docker services to start.
- Standard commands are intentionally minimal: use the README for the product description and `python3 cli_snake.py` as the normal interactive entrypoint.
- In Cursor Cloud, the `keyboard` package cannot capture real keys because the VM has no Linux keyboard input devices. For automated hello-world checks, import `cli_snake`, patch `kb_handler` with simulated events, and call `main()` so the game loop starts, plays, and exits.
- If testing on a machine with real input devices, `keyboard` may require elevated privileges on Linux. When dependencies were installed into the user site, run with `PYTHONPATH=$(python3 -c 'import site; print(site.getusersitepackages())') sudo -E python3 cli_snake.py` or otherwise make the package visible to the elevated interpreter.
