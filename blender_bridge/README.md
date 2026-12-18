# CINE AI — Local Blender Bridge

This is an experimental local renderer. GitHub Pages remains the control panel; Blender runs on your Windows computer. The existing website and Ollama screenplay planner remain in place.

## Requirements
- Windows 10/11
- Python 3.10+
- Blender 4.2 or newer (designed for Blender 5.2)
- No paid API

## Start
1. Download this repository to your computer (GitHub Code → Download ZIP), then extract it.
2. Open PowerShell inside the blender_bridge folder.
3. Run: py server.py
4. Keep the PowerShell window open during rendering.
5. Open CINE AI and click Render with Blender.

The bridge listens only on 127.0.0.1:8765. Health check: http://127.0.0.1:8765/health

If Blender is installed elsewhere, set this before starting the server:
$env:BLENDER_EXE="C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"

## Hardware profile
The first renderer uses procedural 2.5D cartoon shapes, Eevee, 12 FPS and reduced resolution. Start with 2–3 scenes of 3–5 seconds on an 8 GB RAM integrated-graphics laptop. Rendering speed depends on the scene and drivers.

## Current limitations
This is a working foundation, not yet a full Duolingo-quality character animation system. It creates a consistent generic cartoon character, simple scene-specific environments, basic bobbing/gestures and an MP4. Complex object interactions, detailed facial acting, lip-sync, custom character designs and transitions are future upgrades.

## Security
The server binds to localhost only, allows the CINE AI GitHub Pages origin and local development origins, validates scene count and text size, and does not expose Blender to the internet. Render outputs and logs are saved in blender_bridge/jobs.
