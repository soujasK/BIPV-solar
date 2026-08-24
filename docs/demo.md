# Demo Script

A ~5-minute walkthrough for judges, following the brief's demo flow. Start the app per the README quick start (`uvicorn` + `npm run dev`), then open **http://localhost:5173**.

## 1. The 3D city (instant, on load)

The app opens directly into the **3D City Explorer** — no login, no landing page between the judge and the city. The camera frames Patia, the demo's largest district, with every building extruded to its real height and colour-coded by **Solar Suitability** (the default layer) on a real OpenStreetMap basemap.

Say: *"Every one of these ~430 buildings has a full solar assessment behind it — real NASA POWER solar data, run through a documented physics pipeline. This isn't placeholder geometry."*

Rotate, pan, zoom (mouse drag / scroll / right-drag) to show it's a real interactive 3D scene, not a static render.

## 1a. Switch states

Open the **city/state selector** at the top of the sidebar (shows "Jaipur / Rajasthan" or similar). Switch to a different city — the 3D camera flies to the new city, every chart and stat updates, and the top bar shows the new city's own totals.

Say: *"This isn't one hardcoded city — we cover 28 cities right now, one in every Indian state, each assessed against its own real NASA POWER solar data. Watch the average suitability score and payback change when I switch to Jaipur — Rajasthan has genuinely better solar resource than Odisha in real life, and that shows up here without us tuning anything by hand."* Select **"All India"** to show the nationwide aggregate and the state-by-state comparison chart on the Dashboard.

## 2. Switch layers

Click through the **layer selector** (top-left): Solar Suitability → PV Capacity → Annual Generation → CO₂ Reduction → Roof Area → Building Height. Each recolors every building live, with its own legend (gradient + min/max + an info toggle explaining what the layer means).

Say: *"Six different lenses on the same 433 buildings — a planner can immediately see where capacity is concentrated versus where suitability is highest, which aren't always the same buildings."*

## 3. Click a building

Click any building. The camera flies to it, it highlights, and the **detail panel** slides in from the right: Building ID, neighbourhood, height, roof area, usable roof area, solar irradiation, PV capacity, annual generation, the full **suitability score breakdown** (5 sub-scores, each showing its own meter and `x/max`), CO₂ reduction, installation cost, annual savings, payback — and a monthly generation chart.

Say: *"Nothing here is a black box — you can see exactly why this building scored what it did."*

## 4. Search

Use the search box (top bar) to search a building ID or a neighbourhood name (e.g. "Patia"), pick a result — the camera flies there and opens its detail panel, same as a click.

## 5. Rankings

Navigate to **Rankings**. Sort by any column (suitability, capacity, generation, CO₂, payback), apply a filter (e.g. minimum suitability 85), click a row to open its full report page.

## 6. Scenario Simulator

Navigate to **Scenario Simulator**. Move the slider to **50%** (or click the 50% preset). The page shows **Current Scenario (0%) vs Selected Scenario (50%)** across PV capacity, generation, CO₂, investment, and savings, and how many of the 433 buildings would adopt under that scenario (deployment follows suitability — best roofs first).

Click **"View adopted buildings in 3D City"** — it navigates back to the 3D view with all adopted buildings highlighted.

## 7. Budget Optimization — the centerpiece

Navigate to **Optimization**. Enter a budget: **₹5 Crore**. Choose an objective — **Maximum Energy**.

Click **Run Optimization**. The greedy value-density algorithm (see `docs/methodology.md` §7) selects the buildings that maximize total annual generation within budget, and displays: selected building count, total investment, budget utilization %, total PV capacity, annual generation, CO₂ reduction, annual savings.

Click **"View selected buildings in 3D City"** — the 3D city highlights exactly the selected buildings with a distinct outline, and the camera frames them.

Say: *"This is a real budget-allocation algorithm running over real per-building economics, not a hardcoded selection — try a different objective (Maximum CO₂, Maximum Economic Return) and watch the selection change."*

## 8. Methodology

Navigate to **Methodology**. Scroll through the pipeline diagram, the explicit "demo data vs. real data" disclosure, the shading/suitability/optimization algorithm explanations, and the **live assumptions table** (pulled from the running API) — every number the judge just saw traces back to a formula and an assumption on this page.

Say: *"We built this to be inspectable end to end — a city planner using this for real should be able to see exactly what went into every number, not just trust a dashboard."*

## Fallback notes

- If Docker/PostGIS isn't set up in the judging environment, the app runs perfectly with **zero setup** via the in-memory backend (`uvicorn app.main:app` — no database needed at all). This is the default and is what the quick-start instructions use.
- The app has no dependency on a Cesium Ion account or API key — the 3D city and basemap work out of the box.
- If network access to `tile.openstreetmap.org` is unavailable in the judging environment, the 3D buildings still render and are fully interactive; only the basemap imagery would be missing (the globe still shows terrain/atmosphere).
