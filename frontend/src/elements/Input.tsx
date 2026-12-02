import type { InputHTMLAttributes, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";
import "./Input.css";

// The one input of a value (web.md § 9.2), a primitive: the browser's own control in the page's look —
// a line of text, a number, a file (`Input`), a choice of a closed list (`Choice`), a longer text
// (`LongText`) — `mono` for what is typed as code. Its focus is the page's one ring.

const look = (mono?: boolean) => `input ${mono ? "input--mono" : ""}`;

export function Input({ mono, ...rest }: { mono?: boolean } & InputHTMLAttributes<HTMLInputElement>) {
  return <input className={look(mono)} {...rest} />;
}

export function Choice({ mono, ...rest }: { mono?: boolean } & SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={look(mono)} {...rest} />;
}

export function LongText({ mono, ...rest }: { mono?: boolean } & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={`${look(mono)} input--long`} {...rest} />;
}
