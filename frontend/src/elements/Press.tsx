import type { HTMLAttributes, ReactNode } from "react";
import "./Press.css";

// A press with no frame of its own (web.md § 9.2), a primitive: words that act, in one of a closed set
// of looks — a link to where a finding is (`link`), a step back along a trail (`step`), an address to
// follow (`address`), the way to another page (`nav`), or words that keep the look of what they are
// (`plain`). Given `href`, it is a link the browser follows; else a press.

export type Look = "link" | "step" | "address" | "nav" | "plain";

export function Press({ look, href, target, rel, children, ...rest }: {
  look: Look; href?: string; target?: string; rel?: string; children: ReactNode;
} & HTMLAttributes<HTMLElement>) {
  const className = `press press--${look}`;
  if (href !== undefined) return <a className={className} href={href} target={target} rel={rel} {...rest}>{children}</a>;
  return <button type="button" className={className} {...rest}>{children}</button>;
}
