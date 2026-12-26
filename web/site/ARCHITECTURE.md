# Qi Bo Apprentice 3D — Architecture & Web-Debug Loop

```mermaid
flowchart TD
    subgraph DataLayer [Local Data Layer]
        B[site/public/qibo_bundle.json] -->|cases RU/EN/ZH, wuxing_base, bridges| G
        P[data/points.json & meridians.json] --> V
        M[site/public/body/*.glb] --> V
    end

    subgraph Runtime [Three.js + HUD Runtime]
        V[Acu361 Viewer & Scene] -->|window.acu361| G[site/src/qibo_game.ts]
        G -->|traverse scene & clone materials| O[3D Organ Meshes Pulse]
        G -->|pointerup -> viewer.pick| PT[670 Acupoints + Bone Guard]
        G -->|reactive renderHUD| UI[RU / EN / ZH Switcher & Wu Xing Bar]
    end

    subgraph DebugLoop [Headless Web-Debug Loop]
        WP[scripts/web_probe.py] -->|start & poll| SRV[Vite Dev Server :5173]
        WP -->|Chromium / Camoufox| DOM[Real DOM, Network, Console & Scene Probe]
        DOM --> SRV
    end
```
