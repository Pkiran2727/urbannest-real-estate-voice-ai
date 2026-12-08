import { useEffect, useRef } from "react";

interface VentureCanvasStageProps {
  progress: number; // 0 to 1
  mouseOffset: { x: number; y: number };
}

function clamp(v: number, min = 0, max = 1): number {
  return Math.max(min, Math.min(max, v));
}

function segment(progress: number, start: number, end: number): number {
  return clamp((progress - start) / (end - start));
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

function lerpColor(c1: [number, number, number], c2: [number, number, number], t: number): string {
  const r = Math.round(lerp(c1[0], c2[0], t));
  const g = Math.round(lerp(c1[1], c2[1], t));
  const b = Math.round(lerp(c1[2], c2[2], t));
  return `rgb(${r}, ${g}, ${b})`;
}

export function VentureCanvasStage({ progress, mouseOffset }: VentureCanvasStageProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const progressRef = useRef(progress);
  const mouseRef = useRef(mouseOffset);

  progressRef.current = progress;
  mouseRef.current = mouseOffset;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let rafId = 0;
    let time = 0;

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const rect = canvas.getBoundingClientRect();
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };

    resize();
    window.addEventListener("resize", resize);

    const draw = () => {
      time += 0.016;
      const p = progressRef.current;
      const mx = mouseRef.current.x;
      const my = mouseRef.current.y;

      const w = canvas.getBoundingClientRect().width;
      const h = canvas.getBoundingClientRect().height;

      const sSurvey = segment(p, 0.0, 0.22);
      const sFoundation = segment(p, 0.16, 0.42);
      const sTowers = segment(p, 0.36, 0.72);
      const sFacade = segment(p, 0.52, 0.82);
      const sAmenities = segment(p, 0.66, 0.9);
      const sTwilight = segment(p, 0.78, 1.0);

      // Architectural sky progression (Morning Mist -> Clear Daylight -> Warm Dusk -> Evening)
      const skyStops: Array<{ at: number; top: [number, number, number]; bot: [number, number, number] }> = [
        { at: 0.0, top: [26, 35, 48], bot: [74, 93, 114] },
        { at: 0.32, top: [34, 52, 76], bot: [112, 138, 164] },
        { at: 0.68, top: [28, 39, 58], bot: [118, 96, 86] },
        { at: 1.0, top: [15, 22, 34], bot: [32, 46, 66] },
      ];

      let idx = 0;
      while (idx < skyStops.length - 2 && p > skyStops[idx + 1].at) idx++;
      const a = skyStops[idx];
      const b = skyStops[idx + 1];
      const localT = clamp((p - a.at) / (b.at - a.at));

      const skyGrad = ctx.createLinearGradient(0, 0, 0, h * 0.72);
      skyGrad.addColorStop(0, lerpColor(a.top, b.top, localT));
      skyGrad.addColorStop(1, lerpColor(a.bot, b.bot, localT));
      ctx.fillStyle = skyGrad;
      ctx.fillRect(0, 0, w, h);

      // Subtle architectural drafting grid in background
      ctx.save();
      ctx.strokeStyle = "rgba(255, 255, 255, 0.035)";
      ctx.lineWidth = 1;
      const gridStep = 56;
      for (let gx = 0; gx < w; gx += gridStep) {
        ctx.beginPath();
        ctx.moveTo(gx, 0);
        ctx.lineTo(gx, h);
        ctx.stroke();
      }
      for (let gy = 0; gy < h; gy += gridStep) {
        ctx.beginPath();
        ctx.moveTo(0, gy);
        ctx.lineTo(w, gy);
        ctx.stroke();
      }
      ctx.restore();

      // Horizon & ground plane
      const horizonY = h * 0.64 + my * 5;
      const groundGrad = ctx.createLinearGradient(0, horizonY, 0, h);
      groundGrad.addColorStop(0, "#18202B");
      groundGrad.addColorStop(1, "#10161F");
      ctx.fillStyle = groundGrad;
      ctx.fillRect(0, horizonY, w, h - horizonY);

      // Distant city massing silhouette (subtle, understated)
      ctx.save();
      ctx.fillStyle = "rgba(15, 21, 30, 0.55)";
      ctx.beginPath();
      ctx.moveTo(0, horizonY);
      const bars = 32;
      for (let i = 0; i <= bars; i++) {
        const bx = (w / bars) * i;
        const bh = ((Math.sin(i * 1.9) + 1) * 14 + (i % 5) * 9) * 0.75;
        ctx.lineTo(bx, horizonY - bh);
        ctx.lineTo(bx + w / bars, horizonY - bh);
      }
      ctx.lineTo(w, horizonY);
      ctx.closePath();
      ctx.fill();
      ctx.restore();

      const cx = w * 0.58 + mx * 14;
      const cy = h * 0.69 + my * 10;
      const siteW = Math.min(w * 0.62, 740);
      const siteD = siteW * 0.4;

      const drawIsoBox = (
        x: number,
        y: number,
        bw: number,
        bd: number,
        bh: number,
        topColor: string,
        leftColor: string,
        rightColor: string,
        strokeColor?: string
      ) => {
        const hw = bw / 2;
        const hd = bd / 2;

        ctx.fillStyle = leftColor;
        ctx.beginPath();
        ctx.moveTo(x - hw, y - hd);
        ctx.lineTo(x, y);
        ctx.lineTo(x, y - bh);
        ctx.lineTo(x - hw, y - hd - bh);
        ctx.closePath();
        ctx.fill();

        ctx.fillStyle = rightColor;
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x + hw, y - hd);
        ctx.lineTo(x + hw, y - hd - bh);
        ctx.lineTo(x, y - bh);
        ctx.closePath();
        ctx.fill();

        ctx.fillStyle = topColor;
        ctx.beginPath();
        ctx.moveTo(x, y - bh);
        ctx.lineTo(x + hw, y - hd - bh);
        ctx.lineTo(x, y - bd - bh);
        ctx.lineTo(x - hw, y - hd - bh);
        ctx.closePath();
        ctx.fill();

        if (strokeColor) {
          ctx.strokeStyle = strokeColor;
          ctx.lineWidth = 0.9;
          ctx.stroke();
        }
      };

      // Site parcel base
      const parcelTop = sAmenities > 0.2
        ? lerpColor([62, 58, 54], [44, 62, 56], clamp(sAmenities * 1.1))
        : "#3B3734";
      drawIsoBox(cx, cy + siteD * 0.45, siteW, siteD, 12, parcelTop, "#232A34", "#1A2029", "rgba(197, 164, 109, 0.35)");

      // Stage 1: Architectural Survey Grid & Boundary Lines
      if (sSurvey > 0) {
        ctx.save();
        const alpha = sSurvey * (1 - sAmenities * 0.8) * 0.35;
        ctx.strokeStyle = `rgba(197, 164, 109, ${alpha})`;
        ctx.lineWidth = 0.8;
        const lines = 8;
        for (let i = 1; i < lines; i++) {
          const t = i / lines;
          ctx.beginPath();
          ctx.moveTo(lerp(cx - siteW / 2, cx, t), lerp(cy + siteD * 0.45 - siteD / 2 - 12, cy + siteD * 0.45 - 12, t));
          ctx.lineTo(lerp(cx, cx + siteW / 2, t), lerp(cy + siteD * 0.45 - siteD - 12, cy + siteD * 0.45 - siteD / 2 - 12, t));
          ctx.stroke();

          ctx.beginPath();
          ctx.moveTo(lerp(cx, cx - siteW / 2, t), lerp(cy + siteD * 0.45 - siteD - 12, cy + siteD * 0.45 - siteD / 2 - 12, t));
          ctx.lineTo(lerp(cx + siteW / 2, cx, t), lerp(cy + siteD * 0.45 - siteD / 2 - 12, cy + siteD * 0.45 - 12, t));
          ctx.stroke();
        }
        ctx.restore();
      }

      // Stage 2: Substructure & RCC Raft Foundation
      if (sFoundation > 0) {
        ctx.save();
        const pitAlpha = clamp(sFoundation * 1.3) * (1 - clamp((sTowers - 0.5) * 2));
        if (pitAlpha > 0.02) {
          const padW = siteW * 0.27;
          const padD = siteD * 0.31;
          const padDepth = lerp(0, 16, clamp(sFoundation * 1.2));

          drawIsoBox(cx - siteW * 0.17, cy + siteD * 0.14, padW, padD, padDepth, "#6B7280", "#4B5563", "#374151", "rgba(197, 164, 109, 0.45)");
          drawIsoBox(cx + siteW * 0.17, cy + siteD * 0.08, padW, padD, padDepth, "#6B7280", "#4B5563", "#374151", "rgba(197, 164, 109, 0.45)");

          const rebarH = lerp(0, 20, segment(sFoundation, 0.25, 0.9));
          ctx.strokeStyle = `rgba(197, 164, 109, ${0.8 * pitAlpha})`;
          ctx.lineWidth = 1.4;
          for (let i = -2; i <= 2; i++) {
            const rx = cx - siteW * 0.17 + i * 16;
            const ry = cy + siteD * 0.04;
            ctx.beginPath();
            ctx.moveTo(rx, ry);
            ctx.lineTo(rx, ry - rebarH);
            ctx.stroke();
          }
        }
        ctx.restore();
      }

      // Stage 3: Twin Residential Towers
      if (sTowers > 0) {
        const totalFloors = 18;
        const floorH = Math.min(h * 0.022, 13);
        const builtFloorsA = Math.floor(sTowers * totalFloors);
        const builtFloorsB = Math.floor(clamp((sTowers - 0.08) / 0.92) * (totalFloors - 2));

        const drawTower = (tx: number, ty: number, floors: number, bw: number, bd: number) => {
          for (let f = 0; f < floors; f++) {
            const fy = ty - f * floorH;
            const isFacadeDone = f < floors * sFacade + (sFacade > 0.7 ? 4 : 0);

            const topCol = isFacadeDone ? "#2A394A" : "#6B7280";
            const leftCol = isFacadeDone ? "#1F2C3B" : "#4B5563";
            const rightCol = isFacadeDone ? "#16202C" : "#374151";
            const strokeCol = isFacadeDone ? "rgba(203, 213, 225, 0.25)" : "rgba(156, 163, 175, 0.25)";

            drawIsoBox(tx, fy, bw, bd, floorH - 1.5, topCol, leftCol, rightCol, strokeCol);

            if (isFacadeDone && sTwilight > 0.15) {
              const lit = (f * 7 + Math.round(tx)) % 4 !== 0;
              if (lit) {
                ctx.fillStyle = `rgba(246, 211, 145, ${sTwilight * 0.72})`;
                ctx.fillRect(tx - bw * 0.34, fy - bd * 0.24 - floorH * 0.68, bw * 0.17, floorH * 0.42);
                ctx.fillRect(tx + bw * 0.12, fy - bd * 0.24 - floorH * 0.68, bw * 0.17, floorH * 0.42);
              }
            }
          }

          // Crown parapet
          if (floors >= totalFloors - 2 && sAmenities > 0.2) {
            const crownY = ty - floors * floorH;
            drawIsoBox(tx, crownY, bw * 0.84, bd * 0.84, 7, "#334155", "#1E293B", "#0F172A", "rgba(197, 164, 109, 0.5)");
          }
        };

        const towerW = siteW * 0.24;
        const towerD = siteD * 0.28;
        drawTower(cx - siteW * 0.17, cy + siteD * 0.12, builtFloorsA, towerW, towerD);
        drawTower(cx + siteW * 0.18, cy + siteD * 0.06, builtFloorsB, towerW * 0.92, towerD * 0.92);

        // Elevation datum line on Tower A
        if (builtFloorsA > 3) {
          ctx.save();
          const topY = cy + siteD * 0.12 - builtFloorsA * floorH - towerD * 0.4;
          const markerX = cx - siteW * 0.34;
          ctx.strokeStyle = "rgba(197, 164, 109, 0.55)";
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(markerX, cy + siteD * 0.12);
          ctx.lineTo(markerX, topY);
          ctx.stroke();
          ctx.fillStyle = "rgba(226, 232, 240, 0.75)";
          ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, monospace";
          ctx.fillText(`+${builtFloorsA * 3}m`, markerX - 38, topY + 4);
          ctx.restore();
        }

        // Tower Crane
        const craneVis = clamp(sFoundation * 1.5) * (1 - segment(p, 0.76, 0.92));
        if (craneVis > 0.05) {
          ctx.save();
          ctx.globalAlpha = craneVis;
          const craneX = cx + siteW * 0.02;
          const craneBaseY = cy + siteD * 0.05;
          const craneTopY = craneBaseY - Math.max(builtFloorsA * floorH + 52, 105);

          ctx.strokeStyle = "#C5A46D";
          ctx.lineWidth = 3.5;
          ctx.beginPath();
          ctx.moveTo(craneX, craneBaseY);
          ctx.lineTo(craneX, craneTopY);
          ctx.stroke();

          const swing = Math.sin(time * 0.6) * 20;
          ctx.lineWidth = 2.5;
          ctx.beginPath();
          ctx.moveTo(craneX - 42, craneTopY + 4);
          ctx.lineTo(craneX + 104 + swing, craneTopY - 5);
          ctx.stroke();

          ctx.strokeStyle = "rgba(226, 232, 240, 0.7)";
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(craneX + 80 + swing * 0.7, craneTopY - 4);
          ctx.lineTo(craneX + 80 + swing * 0.7, craneTopY + 30 + Math.sin(time * 1.2) * 6);
          ctx.stroke();
          ctx.restore();
        }
      }

      // Stage 4: Clubhouse, Pool & Landscape
      if (sAmenities > 0.05) {
        ctx.save();
        ctx.globalAlpha = clamp(sAmenities * 1.3);

        const clubX = cx + siteW * 0.01;
        const clubY = cy + siteD * 0.28;
        drawIsoBox(clubX, clubY, siteW * 0.19, siteD * 0.22, lerp(0, 24, sAmenities), "#475569", "#334155", "#1E293B", "rgba(197, 164, 109, 0.45)");

        const poolX = cx - siteW * 0.19;
        const poolY = cy + siteD * 0.34;
        const pw = siteW * 0.16;
        const pd = siteD * 0.16;
        ctx.fillStyle = sTwilight > 0.4 ? "#1E4E68" : "#2D6A85";
        ctx.beginPath();
        ctx.moveTo(poolX, poolY);
        ctx.lineTo(poolX + pw / 2, poolY - pd / 2);
        ctx.lineTo(poolX, poolY - pd);
        ctx.lineTo(poolX - pw / 2, poolY - pd / 2);
        ctx.closePath();
        ctx.fill();

        const treeSpots = [
          [cx - siteW * 0.34, cy + siteD * 0.2],
          [cx + siteW * 0.34, cy + siteD * 0.18],
          [cx + siteW * 0.16, cy + siteD * 0.36],
          [cx - siteW * 0.06, cy + siteD * 0.4],
        ];
        for (const [tx, ty] of treeSpots) {
          const treeScale = clamp(sAmenities * 1.2);
          ctx.fillStyle = "#2D4F3E";
          ctx.beginPath();
          ctx.arc(tx, ty - 13 * treeScale, 8.5 * treeScale, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.restore();
      }

      rafId = requestAnimationFrame(draw);
    };

    rafId = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      className="block h-full w-full"
      aria-label="Architectural development progression elevation"
    />
  );
}
