"use client";

import { useLayoutEffect, useRef, type ReactNode } from "react";

const EASE_OUT = "cubic-bezier(0.16, 1, 0.3, 1)";

const fadeUp = [
  { opacity: 0, transform: "translateY(24px)" },
  { opacity: 1, transform: "translateY(0)" },
];

const keyframes: Record<string, Keyframe[]> = {
  nav: [
    { opacity: 0, transform: "translateY(-12px)" },
    { opacity: 1, transform: "translateY(0)" },
  ],
};

export default function IntroMotion({ children }: { children: ReactNode }) {
  const root = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    const scope = root.current;
    if (!scope) return;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const running: Animation[] = [];

    const animate = (target: string, frames: Keyframe[], options: KeyframeAnimationOptions) => {
      const element = scope.querySelector(`[data-motion="${target}"]`);
      if (!element) return;
      const animation = element.animate(frames, { fill: "both", ...options });
      running.push(animation);
      return animation;
    };

    const stopAll = () => running.splice(0).forEach((animation) => animation.cancel());

    const play = () => {
      stopAll();
      if (reducedMotion.matches) return;

      animate("nav", keyframes.nav, { duration: 900, easing: EASE_OUT });
      animate("heading", fadeUp, { duration: 1200, delay: 800, easing: EASE_OUT });
      animate("subtitle", fadeUp, { duration: 1200, delay: 1200, easing: EASE_OUT });
    };

    reducedMotion.addEventListener("change", play);
    play();

    return () => {
      stopAll();
      reducedMotion.removeEventListener("change", play);
    };
  }, []);

  return (
    <div ref={root} className="contents">
      {children}
    </div>
  );
}
