import { useState, type ReactNode } from "react";
import { BookOpenText, ChevronDown, ExternalLink } from "lucide-react";
import clsx from "clsx";
import { useApi } from "@/hooks/useApi";
import { api } from "@/services/api";
import { Loading, ErrorState } from "@/components/ui/Loading";
import { Card } from "@/components/ui/Card";
import { titleCase } from "@/lib/format";

const WORKFLOW_STEPS = [
  "Building / Geospatial Data",
  "LOD-1 3D City Model",
  "Roof / Building Analysis",
  "Solar Irradiation",
  "Solar Suitability",
  "PV Potential",
  "Energy Generation",
  "CO₂ Impact",
  "Financial Estimates",
  "Interactive 3D Visualization",
  "Building Ranking",
  "Scenario Analysis",
];

/**
 * Collapsed by default with a one-line teaser, so the page reads as a
 * scannable list of claims rather than a wall of prose -- the full
 * technical detail is one click away for anyone who wants to verify it,
 * rather than forced on everyone up front.
 */
function Section({
  title,
  teaser,
  defaultOpen = false,
  children,
}: {
  title: string;
  teaser: string;
  defaultOpen?: boolean;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <section className="mb-3 overflow-hidden rounded-xl border border-white/8 bg-panel/40">
      <button
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center justify-between gap-4 px-4.5 py-3.5 text-left transition-colors hover:bg-white/[0.03]"
      >
        <div className="min-w-0">
          <h2 className="text-[15px] font-semibold text-text-primary">{title}</h2>
          {!open && <p className="mt-0.5 truncate text-[13px] text-text-muted">{teaser}</p>}
        </div>
        <ChevronDown
          size={16}
          className={clsx("shrink-0 text-text-muted transition-transform", open && "rotate-180")}
        />
      </button>
      {open && (
        <div className="space-y-2.5 border-t border-white/8 px-4.5 py-4 text-[14px] leading-relaxed text-text-secondary animate-fade-in">
          {children}
        </div>
      )}
    </section>
  );
}

export default function Methodology() {
  const { data, loading, error } = useApi(() => api.getAssumptions(), []);

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-[820px] px-8 py-8">
        <div className="mb-1 flex items-center gap-2.5">
          <BookOpenText size={18} className="text-brand" />
          <h1 className="text-[19px] font-semibold tracking-tight text-text-primary">
            Methodology &amp; Assumptions
          </h1>
        </div>
        <p className="mb-6 text-[14px] text-text-secondary">
          Every number here is real retrieved data, a documented calculation, or an explicitly
          labeled assumption. Tap a section to see which, and why.
        </p>

        {/* Pipeline stays always visible -- it's a compact visual strip, not prose. */}
        <div className="mb-6 flex flex-wrap items-center gap-1.5">
          {WORKFLOW_STEPS.map((step, i) => (
            <div key={step} className="flex items-center gap-1.5">
              <span className="rounded-lg border border-white/10 bg-white/[0.03] px-2.5 py-1.5 text-[12.5px] text-text-primary">
                {step}
              </span>
              {i < WORKFLOW_STEPS.length - 1 && <span className="text-text-muted">→</span>}
            </div>
          ))}
        </div>

        <Section
          title="Scope: original problem vs. this implementation"
          teaser="Independent implementation of the SIH BIPV brief, not the original submission."
        >
          <p>
            This project builds on the SIH problem statement{" "}
            <em>&ldquo;Building Integrated Photo-voltaic (BIPV) potential assessment and
            visualisation using LOD-1 3D City Model.&rdquo;</em> It is <strong>not</strong> the
            original SIH submission. It is an independent implementation of that problem
            direction, built for Prasunethon 2.0. Novelty in this build comes from the interactive
            3D experience, the transparent suitability scoring, city-wide ranking, scenario
            simulation, and budget optimization, not from the BIPV assessment concept itself,
            which the original problem statement already establishes.
          </p>
        </Section>

        <Section
          title="Demo data: what's real, what's synthetic"
          teaser="Buildings are synthetic geometry; solar climatology is real NASA POWER data, per city."
          defaultOpen
        >
          <p>
            Building footprints, heights and neighbourhoods in this demo are{" "}
            <strong className="text-status-warning">simulated</strong>: a procedurally generated
            street-grid layout centred on real districts/localities across 28 cities, one per
            Indian state (e.g. Bhubaneswar&rsquo;s five Odisha districts: Patia, Chandrasekharpur,
            Saheed Nagar, Old Town, Nayapalli; through to Chennai&rsquo;s T Nagar, Hyderabad&rsquo;s
            Banjara Hills and Gangtok&rsquo;s MG Marg), not a survey or OpenStreetMap extract. They
            are realistic in scale and density but should never be read as measured cadastral data.
            An importer (<code className="rounded bg-white/8 px-1 py-0.5 text-[12.5px]">scripts/import_buildings.py</code>)
            can ingest real GeoJSON/OSM building data using the same schema at any time.
          </p>
          <p>
            The <strong className="text-text-primary">solar resource input is real</strong>: NASA
            POWER 20-year (2001-2020) monthly climatology (GHI, DHI, DNI, temperature), retrieved
            separately for each city&rsquo;s own coordinates from the NASA POWER Climatology API and
            committed per-city at <code className="rounded bg-white/8 px-1 py-0.5 text-[12.5px]">data/nasa_power_climatology_&lt;city&gt;.json</code> (see <code className="rounded bg-white/8 px-1 py-0.5 text-[12.5px]">data/cities.json</code> for the full registry). Every city is assessed against its own real solar resource, not one city&rsquo;s numbers reused for the rest.
          </p>
          <p>
            This 20-year climatology is intentionally a <strong className="text-text-primary">static average</strong>,
            not live weather. It&rsquo;s the correct basis for the long-term annual estimates
            (suitability, PV capacity, generation, CO&#8322;, payback) computed everywhere else on
            this site. The <strong className="text-text-primary">Live conditions</strong> panel on
            the Dashboard is the one exception: it polls Open-Meteo&rsquo;s current-conditions API
            every 60 seconds for genuinely real-time GHI, temperature, wind and sky state, kept
            visually and computationally separate so it never gets blended into those long-term
            figures.
          </p>
        </Section>

        <Section
          title="Solar irradiance model"
          teaser="Monthly GHI/DHI/DNI from NASA POWER, transposed to plane-of-array via pvlib."
        >
          <p>
            NASA POWER provides monthly-average GHI/DHI/DNI (kWh/m²/day) already decomposed into
            beam and diffuse components, so no Erbs-style re-decomposition is needed. For each month,
            the sun position at solar noon on a representative day (the 15th) is computed with{" "}
            <strong className="text-text-primary">pvlib</strong>, then fed into pvlib&rsquo;s
            isotropic sky-diffuse transposition model for the assumed roof mounting tilt/azimuth.
            The resulting POA/GHI ratio for that moment is applied as the month&rsquo;s
            transposition factor: the standard &ldquo;representative day&rdquo; simplification for
            monthly-resolution studies where hourly series aren&rsquo;t available.
          </p>
        </Section>

        <Section
          title="Shading approximation"
          teaser="Geometric estimate at 3 times/month using neighbour heights, not ray-traced physics."
        >
          <p>
            LOD-1 geometry has no roof detail to ray-trace against, so shading is estimated
            geometrically: for three representative times per month (09:00, 12:00, 15:00 local
            solar time), every taller neighbouring building within the search radius is checked:
            if it sits roughly between the subject roof and the sun, its shadow length
            (height difference ÷ tan(solar altitude)) is compared against the distance between the
            buildings. This is an explicit approximation, not ray-traced physics, and is documented
            as such throughout the codebase.
          </p>
        </Section>

        <Section
          title="Suitability score (0-100)"
          teaser="Weighted sum of 5 transparent sub-scores; full breakdown on every building."
        >
          <p>
            A transparent weighted sum of five sub-scores, each a linear interpolation between a
            documented worst/best benchmark (not fitted to this dataset): Solar Irradiation (40),
            Roof Availability (20), Shading (20), Generation (10), Economic Feasibility (10). The
            full breakdown is shown on every building&rsquo;s detail panel; there is no hidden
            model.
          </p>
        </Section>

        <Section
          title="Budget optimization algorithm"
          teaser="Greedy value-density heuristic for the underlying 0/1 knapsack problem."
        >
          <p>
            Building selection under a budget constraint is a 0/1 knapsack problem, which is
            NP-hard exactly. This system uses a greedy, value-density heuristic (sort by
            objective-value ÷ cost, then fill the budget, skipping items that don&rsquo;t fit so
            smaller high-density items further down the list still get picked up). This is optimal
            for the fractional relaxation and typically near-optimal here since individual building
            costs are small relative to city-scale budgets. It was chosen over an exact DP/ILP
            solve to keep optimization requests interactive.
          </p>
        </Section>

        <Section
          title="Live assumptions"
          teaser="Every configurable number behind every calculation, pulled live from the API."
          defaultOpen
        >
          {loading && <Loading label="Loading assumptions..." />}
          {error && <ErrorState message={error} />}
          {data && (
            <div className="overflow-x-auto rounded-xl border border-white/8">
              <table className="w-full text-[13px]">
                <tbody>
                  {data.assumptions.map((a, i) => (
                    <tr key={a.key} className={i % 2 === 0 ? "bg-white/[0.02]" : ""}>
                      <td className="whitespace-nowrap px-3.5 py-2.5 align-top font-mono text-text-primary">
                        {titleCase(a.key)}
                      </td>
                      <td className="whitespace-nowrap px-3.5 py-2.5 align-top font-mono font-semibold text-brand">
                        {a.value}
                      </td>
                      <td className="px-3.5 py-2.5 align-top leading-relaxed text-text-secondary">
                        {a.description}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Section>

        <Section
          title="Limitations"
          teaser="Synthetic geometry, approximated shading, no roof shape, indicative financials."
          defaultOpen
        >
          <ul className="list-disc space-y-1.5 pl-5">
            <li>Building geometry in this demo is synthetic, not surveyed; see &ldquo;Demo data&rdquo; above.</li>
            <li>Shading is a geometric approximation at three times/month, not full ray-tracing.</li>
            <li>Roof obstructions (HVAC, vents, parapets) are not individually mapped; a single configurable usable-fraction assumption stands in for them.</li>
            <li>LOD-1 geometry has no roof shape, so every roof is modelled as flat with a uniform assumed mounting tilt.</li>
            <li>Financial assumptions (capex, tariff, O&amp;M) are indicative defaults, editable but not site-surveyed quotes.</li>
          </ul>
        </Section>

        <Card className="mt-3 p-5">
          <div className="flex items-center gap-2 text-[13.5px] text-text-secondary">
            <ExternalLink size={13} />
            Full data source citations, API reference and database schema are in the repository
            under <code className="rounded bg-white/8 px-1 py-0.5">docs/</code>.
          </div>
        </Card>
      </div>
    </div>
  );
}
