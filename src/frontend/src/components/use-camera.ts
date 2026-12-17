import { type PointerEvent as ReactPointerEvent, useCallback, useEffect, useRef, useState } from "react";

import { between, type Point, type View, viewBox, whole, zoomAt } from "@/lib/graph-view";

const FLIGHT = 600;
/** A press that moves further than this is a drag, not a click. */
const SLACK = 4;
/** Used where nothing is laid out, as in unit tests. */
const PIXELS = 700;

const ease = (t: number) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);
const still = () => window.matchMedia?.("(prefers-reduced-motion: no-preference)").matches !== true;

/** The shorter side of the picture on screen: what the view's square is drawn across. */
const pixelsOf = (svg: SVGSVGElement | null) => (svg && Math.min(svg.clientWidth, svg.clientHeight)) || PIXELS;

/** Where a place on screen is in the drawing. */
function pointAt(svg: SVGSVGElement, view: View, clientX: number, clientY: number): Point {
  const box = svg.getBoundingClientRect();
  const unit = view.size / pixelsOf(svg);
  return { x: view.x + (clientX - box.left - box.width / 2) * unit, y: view.y + (clientY - box.top - box.height / 2) * unit };
}

/**
 * The picture moves by changing the element itself, so thousands of circles are not drawn again for
 * every step; `view` catches up when the movement ends, to choose what is worth drawing and naming.
 */
export function useCamera(size: number) {
  const svg = useRef<SVGSVGElement>(null);
  const now = useRef(whole(size));
  // the view worth drawing for, and how many pixels it is drawn across
  const [shot, setShot] = useState(() => ({ view: whole(size), pixels: PIXELS }));
  const frame = useRef(0);
  const rest = useRef<ReturnType<typeof setTimeout>>(undefined);
  const press = useRef<{ x: number; y: number; moved: boolean }>(undefined);

  const show = useCallback((next: View) => {
    now.current = next;
    svg.current?.setAttribute("viewBox", viewBox(next));
  }, []);

  const commit = useCallback(() => setShot({ view: now.current, pixels: pixelsOf(svg.current) }), []);

  useEffect(() => {
    if (!svg.current || typeof ResizeObserver === "undefined") return;
    const watcher = new ResizeObserver(commit);
    watcher.observe(svg.current);
    return () => watcher.disconnect();
  }, [commit]);

  const stop = useCallback(() => {
    cancelAnimationFrame(frame.current);
    clearTimeout(rest.current);
  }, []);

  const settle = useCallback(() => {
    clearTimeout(rest.current);
    rest.current = setTimeout(commit, 120);
  }, [commit]);

  const fly = useCallback(
    (target: View) => {
      stop();
      const from = now.current;
      if (still()) {
        show(target);
        commit();
        return;
      }
      let began: number | undefined;
      const step = (time: number) => {
        began ??= time;
        const t = Math.min(1, (time - began) / FLIGHT);
        show(between(from, target, ease(t)));
        if (t < 1) frame.current = requestAnimationFrame(step);
        else commit();
      };
      frame.current = requestAnimationFrame(step);
    },
    [commit, show, stop],
  );

  /** Closer or further about the middle. */
  const zoom = useCallback((factor: number) => fly(zoomAt(now.current, now.current, factor)), [fly]);

  const pan = useCallback(
    (right: number, down: number) => {
      const { x, y, size: side } = now.current;
      fly({ x: x + right * side, y: y + down * side, size: side });
    },
    [fly],
  );

  // the wheel must not also scroll the page, which only a listener added this way can prevent
  useEffect(() => {
    const element = svg.current;
    if (!element) return;
    const wheel = (event: WheelEvent) => {
      event.preventDefault();
      stop();
      const at = pointAt(element, now.current, event.clientX, event.clientY);
      show(zoomAt(now.current, at, Math.exp(event.deltaY * 0.0015)));
      settle();
    };
    element.addEventListener("wheel", wheel, { passive: false });
    return () => element.removeEventListener("wheel", wheel);
  }, [settle, show, stop]);

  useEffect(() => stop, [stop]);

  const drag = {
    onPointerDown(event: ReactPointerEvent) {
      press.current = { x: event.clientX, y: event.clientY, moved: false };
    },
    onPointerMove(event: ReactPointerEvent) {
      const held = press.current;
      if (!held || !event.buttons) return;
      const right = event.clientX - held.x;
      const down = event.clientY - held.y;
      if (!held.moved && Math.hypot(right, down) < SLACK) return;
      stop();
      press.current = { x: event.clientX, y: event.clientY, moved: true };
      const unit = now.current.size / pixelsOf(svg.current);
      show({ ...now.current, x: now.current.x - right * unit, y: now.current.y - down * unit });
      settle();
    },
  };

  /** True when the click that just came was the end of a drag. */
  const dragged = () => Boolean(press.current?.moved);

  return { svg, ...shot, fly, zoom, pan, drag, dragged };
}
