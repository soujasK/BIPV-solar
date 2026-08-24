import { forwardRef, useEffect, useImperativeHandle, useRef } from "react";
import * as Cesium from "cesium";
import type { BuildingFeature } from "@/types/api";
import type { LayerKey } from "@/types/api";
import { colorForValue } from "@/lib/colorScales";

const LAYER_FIELD: Record<LayerKey, keyof BuildingFeature["properties"]> = {
  suitability: "suitability_total",
  solar: "suitability_total",
  capacity: "capacity_kwp",
  generation: "annual_energy_mwh",
  co2: "co2_avoided_tonnes_per_year",
  roof_area: "usable_roof_area_m2",
  height: "height_m",
};

const HIGHLIGHT_OUTLINE = Cesium.Color.fromCssColorString("#f5a524");
const SELECTED_OUTLINE = Cesium.Color.fromCssColorString("#ffffff");
const DEFAULT_OUTLINE = Cesium.Color.fromCssColorString("#0a0e16").withAlpha(0.55);

export interface CesiumCityViewHandle {
  flyToBuilding: (buildingId: string) => void;
  flyToBuildings: (buildingIds: string[]) => void;
  resetView: () => void;
}

interface CesiumCityViewProps {
  buildings: BuildingFeature[];
  layer: LayerKey;
  layerMinMax: { min: number; max: number } | null;
  highlightedIds?: Set<string>;
  selectedId?: string | null;
  onSelectBuilding: (id: string | null) => void;
  onHoverBuilding?: (id: string | null) => void;
  cityCenter: { lat: number; lon: number };
}

function ringToPositions(coords: number[][]): Cesium.Cartesian3[] {
  const ring = [...coords];
  const first = ring[0];
  const last = ring[ring.length - 1];
  if (first[0] === last[0] && first[1] === last[1]) ring.pop();
  const flat: number[] = [];
  for (const [lon, lat] of ring) flat.push(lon, lat);
  return Cesium.Cartesian3.fromDegreesArray(flat);
}

/**
 * A framing point + altitude that comfortably fits every building
 * footprint in view under a fixed camera pitch -- computed directly from
 * data (not Cesium's zoomTo/flyTo bounding-sphere promise, which this
 * Cesium version leaves permanently unresolved for large Entity/
 * EntityCollection targets in some environments, and not a Rectangle
 * destination + custom orientation, which over-computes distance
 * significantly once tilted). Deliberately simple: centre point plus a
 * height derived from the bounding box's ground diagonal.
 */
function framingView(buildings: BuildingFeature[]): { lon: number; lat: number; heightM: number } | null {
  if (buildings.length === 0) return null;
  let west = Infinity, south = Infinity, east = -Infinity, north = -Infinity;
  for (const f of buildings) {
    for (const [lon, lat] of f.geometry.coordinates[0]) {
      if (lon < west) west = lon;
      if (lon > east) east = lon;
      if (lat < south) south = lat;
      if (lat > north) north = lat;
    }
  }
  const centerLon = (west + east) / 2;
  const centerLat = (south + north) / 2;
  const metersPerDegLon = 111_320 * Math.cos(Cesium.Math.toRadians(centerLat));
  const metersPerDegLat = 110_540;
  const spanM = Math.hypot((east - west) * metersPerDegLon, (north - south) * metersPerDegLat);
  const heightM = Math.min(30_000, Math.max(900, spanM * 0.9));
  return { lon: centerLon, lat: centerLat, heightM };
}

/**
 * The initial, first-impression camera view specifically: framing the
 * *whole* city (framingView above) at true city scale makes every
 * individual building a barely-visible speck, since a real city's
 * districts are typically several km apart -- not the striking "3D city"
 * first impression the app should open on. Instead, default to the
 * single largest cluster of buildings (by neighbourhood), which is both
 * visually compelling immediately and a reasonable generic heuristic for
 * any imported city (its densest urban core). The 3D city, layers and
 * every other building remain fully reachable by panning/zooming or via
 * "Reset view", which does fit the true full extent.
 */
function initialFramingView(buildings: BuildingFeature[]): { lon: number; lat: number; heightM: number } | null {
  if (buildings.length === 0) return null;
  const byNeighborhood = new Map<string, BuildingFeature[]>();
  for (const b of buildings) {
    const key = b.properties.neighborhood_code || b.properties.neighborhood;
    const group = byNeighborhood.get(key);
    if (group) group.push(b);
    else byNeighborhood.set(key, [b]);
  }
  let largest: BuildingFeature[] = [];
  for (const group of byNeighborhood.values()) {
    if (group.length > largest.length) largest = group;
  }
  const view = framingView(largest);
  if (!view) return null;
  // A little wider than a tight fit, and clamped to a range that reads as
  // "a neighbourhood of a city" rather than either a single block or the
  // whole metro area.
  return { ...view, heightM: Math.min(1900, Math.max(850, view.heightM * 1.1)) };
}

const CesiumCityView = forwardRef<CesiumCityViewHandle, CesiumCityViewProps>(function CesiumCityView(
  { buildings, layer, layerMinMax, highlightedIds, selectedId, onSelectBuilding, onHoverBuilding, cityCenter },
  ref
) {
  const containerRef = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<Cesium.Viewer | null>(null);
  const entityMapRef = useRef<Map<string, Cesium.Entity>>(new Map());
  const hoveredIdRef = useRef<string | null>(null);
  const hasFitInitialViewRef = useRef(false);

  // --- Viewer lifecycle -----------------------------------------------
  useEffect(() => {
    if (!containerRef.current) return;

    let cancelled = false;
    let viewer: Cesium.Viewer | null = null;
    let handler: Cesium.ScreenSpaceEventHandler | null = null;
    let resizeObserver: ResizeObserver | null = null;
    let rafId: number | null = null;

    function initViewer() {
      const container = containerRef.current;
      if (cancelled || !container) return;

      // Guard against a real Cesium/React race: constructing the Viewer
      // while its container still has zero layout size throws deep inside
      // Cesium's framebuffer setup ("Expected width to be greater than 0")
      // and permanently kills its render loop on the very first frame,
      // leaving a black canvas with no further tile requests. Defer
      // construction (poll via rAF) until the container actually has size.
      if (container.clientWidth === 0 || container.clientHeight === 0) {
        rafId = requestAnimationFrame(initViewer);
        return;
      }

      // Scoped to this viewer instance, not the component's whole
      // lifetime: React StrictMode's dev-only double-invoke of effects
      // destroys and recreates the viewer once on mount, and this ref
      // must not carry a stale "already fit" flag over from the
      // discarded first instance into the one that actually survives.
      hasFitInitialViewRef.current = false;

      viewer = new Cesium.Viewer(container, {
        // Free, token-free OSM raster tiles -- no Cesium Ion account
        // required to run this demo. See docs/data-sources.md for the OSM
        // tile usage policy note.
        baseLayer: new Cesium.ImageryLayer(
          new Cesium.OpenStreetMapImageryProvider({ url: "https://tile.openstreetmap.org/" })
        ),
        terrainProvider: new Cesium.EllipsoidTerrainProvider(),
        baseLayerPicker: false,
        animation: false,
        timeline: false,
        fullscreenButton: false,
        geocoder: false,
        homeButton: false,
        infoBox: false,
        navigationHelpButton: false,
        selectionIndicator: false,
        sceneModePicker: true,
        shadows: false,
      });

      viewer.scene.globe.enableLighting = false;
      viewer.scene.globe.baseColor = Cesium.Color.fromCssColorString("#0a0e16");
      viewer.scene.backgroundColor = Cesium.Color.fromCssColorString("#05070c");
      viewer.scene.fog.enabled = true;
      if (viewer.scene.skyAtmosphere) viewer.scene.skyAtmosphere.hueShift = -0.02;

      if (import.meta.env.DEV) {
        (window as unknown as { __viewer?: Cesium.Viewer }).__viewer = viewer;
      }

      // Belt-and-suspenders alongside the zero-size guards above and in
      // the ResizeObserver: Cesium's CesiumWidget has its own internal
      // window-resize handling in addition to our custom ResizeObserver,
      // so a transient zero-size layout pass can still reach
      // FramebufferManager from a path we don't directly control. When
      // that throws, Cesium sets useDefaultRenderLoop=false and stops
      // rendering permanently ("Rendering has stopped") -- recover by
      // re-enabling the render loop once the container is valid again,
      // rather than leaving the 3D city dead for the rest of the session.
      viewer.scene.renderError.addEventListener((_scene, error) => {
        if (import.meta.env.DEV) {
          // eslint-disable-next-line no-console
          console.error("CESIUM RENDER ERROR (recovering):", error);
        }
        requestAnimationFrame(function tryRecover() {
          if (cancelled || !viewerRef.current) return;
          if (container.clientWidth > 0 && container.clientHeight > 0) {
            viewerRef.current.useDefaultRenderLoop = true;
            viewerRef.current.resize();
            viewerRef.current.scene.requestRender();
          } else {
            requestAnimationFrame(tryRecover);
          }
        });
      });

      viewer.camera.setView({
        destination: Cesium.Cartesian3.fromDegrees(cityCenter.lon, cityCenter.lat, 9000),
        orientation: { pitch: Cesium.Math.toRadians(-45), heading: 0 },
      });

      handler = new Cesium.ScreenSpaceEventHandler(viewer.scene.canvas);

      handler.setInputAction((movement: Cesium.ScreenSpaceEventHandler.PositionedEvent) => {
        const picked = viewer!.scene.pick(movement.position);
        const id: string | undefined = picked?.id?.properties?.building_id?.getValue?.();
        onSelectBuilding(id ?? null);
      }, Cesium.ScreenSpaceEventType.LEFT_CLICK);

      handler.setInputAction((movement: Cesium.ScreenSpaceEventHandler.MotionEvent) => {
        const picked = viewer!.scene.pick(movement.endPosition);
        const id: string | undefined = picked?.id?.properties?.building_id?.getValue?.();
        viewer!.scene.canvas.style.cursor = id ? "pointer" : "default";
        if (id !== hoveredIdRef.current) {
          hoveredIdRef.current = id ?? null;
          onHoverBuilding?.(id ?? null);
          viewer!.scene.requestRender();
        }
      }, Cesium.ScreenSpaceEventType.MOUSE_MOVE);

      // Keep Cesium's internal framebuffers in sync with the container --
      // needed both for window resizes and for our own layout changes
      // (the detail drawer opening/closing, filter panel toggling, etc.).
      // Same zero-size hazard as the initial mount (see initViewer above):
      // a transient layout pass with clientWidth/Height briefly at 0 (e.g.
      // mid-reflow while other UI updates around the map) makes
      // viewer.resize() hand Cesium's FramebufferManager a 0-sized
      // texture request, which throws and permanently halts the render
      // loop. Skip the resize entirely on a zero-size tick; the next
      // real resize (or requestRender from elsewhere) recovers it.
      resizeObserver = new ResizeObserver(() => {
        if (container.clientWidth === 0 || container.clientHeight === 0) return;
        viewer?.resize();
        viewer?.scene.requestRender();
      });
      resizeObserver.observe(container);

      viewerRef.current = viewer;
    }

    initViewer();

    return () => {
      cancelled = true;
      if (rafId !== null) cancelAnimationFrame(rafId);
      resizeObserver?.disconnect();
      handler?.destroy();
      viewer?.destroy();
      viewerRef.current = null;
      entityMapRef.current.clear();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // --- Build/update entities when the building list changes -----------
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;

    viewer.entities.removeAll();
    entityMapRef.current.clear();

    for (const feature of buildings) {
      const positions = ringToPositions(feature.geometry.coordinates[0]);
      const entity = viewer.entities.add({
        polygon: {
          hierarchy: new Cesium.PolygonHierarchy(positions),
          extrudedHeight: feature.properties.height_m,
          height: 0,
          material: Cesium.Color.WHITE,
          outline: true,
          outlineColor: DEFAULT_OUTLINE,
          outlineWidth: 1,
          closeTop: true,
          closeBottom: true,
        },
        properties: {
          building_id: feature.properties.building_id,
        },
      });
      entityMapRef.current.set(feature.properties.building_id, entity);
    }

    // On first load, frame the camera to fit every building rather than a
    // fixed altitude above the administrative city-centre point -- the
    // demo's five districts are spread several km apart, so a fixed
    // altitude there often shows empty basemap with no buildings in
    // frame. The bounding rectangle is computed directly from the
    // GeoJSON coordinates (not via Viewer.zoomTo's bounding-sphere
    // promise, which depends on the entity geometry pipeline having
    // settled across a render frame or two -- computing it ourselves is
    // synchronous and immediate). Subsequent building-list updates
    // (filters) don't re-fit, so the camera doesn't jump around while
    // the user is exploring.
    if (!hasFitInitialViewRef.current && buildings.length > 0) {
      hasFitInitialViewRef.current = true;
      const view = initialFramingView(buildings);
      if (view) {
        viewer.camera.setView({
          destination: Cesium.Cartesian3.fromDegrees(view.lon, view.lat, view.heightM),
          orientation: { heading: 0, pitch: Cesium.Math.toRadians(-90), roll: 0 },
        });
      }
    }

    viewer.scene.requestRender();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [buildings]);

  // --- Recolor entities on layer change --------------------------------
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !layerMinMax) return;
    const field = LAYER_FIELD[layer];

    for (const feature of buildings) {
      const entity = entityMapRef.current.get(feature.properties.building_id);
      if (!entity?.polygon) continue;
      const raw = feature.properties[field];
      const value = typeof raw === "number" ? raw : 0;
      const hex = colorForValue(layer, value, layerMinMax.min, layerMinMax.max);
      entity.polygon.material = new Cesium.ColorMaterialProperty(
        Cesium.Color.fromCssColorString(hex).withAlpha(0.92)
      );
    }
    viewer.scene.requestRender();
  }, [buildings, layer, layerMinMax]);

  // --- Highlight optimization/scenario selection + selected building --
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;

    for (const [id, entity] of entityMapRef.current) {
      if (!entity.polygon) continue;
      if (id === selectedId) {
        entity.polygon.outlineColor = new Cesium.ConstantProperty(SELECTED_OUTLINE);
        entity.polygon.outlineWidth = new Cesium.ConstantProperty(3);
      } else if (highlightedIds?.has(id)) {
        entity.polygon.outlineColor = new Cesium.ConstantProperty(HIGHLIGHT_OUTLINE);
        entity.polygon.outlineWidth = new Cesium.ConstantProperty(2.5);
      } else {
        entity.polygon.outlineColor = new Cesium.ConstantProperty(DEFAULT_OUTLINE);
        entity.polygon.outlineWidth = new Cesium.ConstantProperty(1);
      }
    }
    viewer.scene.requestRender();
  }, [selectedId, highlightedIds, buildings]);

  // --- Imperative API ----------------------------------------------------
  useImperativeHandle(
    ref,
    () => ({
      flyToBuilding: (buildingId: string) => {
        const viewer = viewerRef.current;
        const entity = entityMapRef.current.get(buildingId);
        if (!viewer || !entity) return;
        viewer.flyTo(entity, {
          duration: 1.4,
          offset: new Cesium.HeadingPitchRange(0, Cesium.Math.toRadians(-35), 320),
        });
      },
      flyToBuildings: (buildingIds: string[]) => {
        const viewer = viewerRef.current;
        if (!viewer) return;
        const idSet = new Set(buildingIds);
        const matched = buildings.filter((b) => idSet.has(b.properties.building_id));
        const view = framingView(matched);
        if (!view) return;
        viewer.camera.flyTo({
          destination: Cesium.Cartesian3.fromDegrees(view.lon, view.lat, view.heightM),
          orientation: { heading: 0, pitch: Cesium.Math.toRadians(-90), roll: 0 },
          duration: 1.4,
        });
      },
      resetView: () => {
        const viewer = viewerRef.current;
        const view = framingView(buildings);
        if (!viewer || !view) return;
        viewer.camera.flyTo({
          destination: Cesium.Cartesian3.fromDegrees(view.lon, view.lat, view.heightM),
          orientation: { heading: 0, pitch: Cesium.Math.toRadians(-90), roll: 0 },
          duration: 1.2,
        });
      },
    }),
    [cityCenter, buildings]
  );

  return <div ref={containerRef} className="h-full w-full" />;
});

export default CesiumCityView;
