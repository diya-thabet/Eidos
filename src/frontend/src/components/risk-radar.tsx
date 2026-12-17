import type { Risk } from "@/lib/risk";

const SIZE = 260;
const RADIUS = 80;

/** The point `value` of 100 along the spoke of one measure. */
function at(spoke: number, spokes: number, value: number): [number, number] {
  const angle = (2 * Math.PI * spoke) / spokes - Math.PI / 2;
  const length = (RADIUS * value) / 100;
  return [SIZE / 2 + length * Math.cos(angle), SIZE / 2 + length * Math.sin(angle)];
}

const outline = (values: number[]) => values.map((value, spoke) => at(spoke, values.length, value).join(",")).join(" ");

/** A picture of the measures. It adds nothing to the list under it, which is what a screen reader gets. */
export function RiskRadar({ risks }: { risks: Risk[] }) {
  return (
    <svg
      viewBox={`0 0 ${SIZE} ${SIZE}`}
      role="img"
      aria-label="Risk radar; the same numbers are listed below"
      className="mx-auto w-full max-w-sm"
    >
      {[25, 50, 75, 100].map((ring) => (
        <polygon key={ring} points={outline(risks.map(() => ring))} fill="none" stroke="currentColor" opacity="0.25" />
      ))}
      <polygon
        className="origin-center motion-safe:transition motion-safe:duration-700 motion-safe:ease-out motion-safe:starting:scale-0"
        points={outline(risks.map((risk) => risk.value))}
        fill="currentColor"
        fillOpacity="0.2"
        stroke="currentColor"
      />
      {risks.map((risk, spoke) => {
        const [x, y] = at(spoke, risks.length, 130);
        return (
          <text key={risk.label} x={x} y={y} textAnchor="middle" fontSize="11" fill="currentColor">
            {risk.label}
          </text>
        );
      })}
    </svg>
  );
}
