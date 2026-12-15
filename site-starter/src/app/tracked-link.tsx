"use client";

import type { ReactNode } from "react";
import { captureEvent } from "@/lib/analytics";

type TrackedLinkProps = {
  children: ReactNode;
  className?: string;
  href: string;
  label: string;
  group: string;
  destination: string;
  context?: string;
  target?: string;
  rel?: string;
};

export function TrackedLink({
  children,
  className,
  href,
  label,
  group,
  destination,
  context,
  target,
  rel,
}: TrackedLinkProps) {
  return (
    <a
      className={className}
      href={href}
      target={target}
      rel={rel}
      onClick={() =>
        captureEvent("site_link_clicked", {
          link_label: label,
          link_group: group,
          link_destination: destination,
          link_context: context,
          link_url: href,
        })
      }
    >
      {children}
    </a>
  );
}
