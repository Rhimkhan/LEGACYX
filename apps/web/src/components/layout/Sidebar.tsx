"use client";

import { useEffect } from "react";
import Link from "next/link";
import { Shield, X } from "lucide-react";
import { Navigation } from "@/components/layout/Navigation";

interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

function SidebarBrand() {
  return (
    <Link
      href="/"
      className="flex h-16 items-center gap-3 border-b border-[var(--border-subtle)] px-5"
    >
      <div
        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-[var(--accent-border)] bg-[var(--accent-tint)]"
        aria-hidden="true"
      >
        <Shield className="h-4 w-4 text-[#e07a88]" />
      </div>
      <div className="min-w-0">
        <p className="truncate text-sm font-semibold tracking-[0.08em] text-[var(--text-primary)]">
          LEGACYX
        </p>
        <p className="truncate text-[10px] font-medium uppercase tracking-wider text-[var(--text-muted)]">
          Modernization Console
        </p>
      </div>
    </Link>
  );
}

function SidebarFooter() {
  return (
    <div className="mt-auto border-t border-[var(--border-subtle)] p-4">
      <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-3">
        <div className="flex items-center gap-2">
          <span
            aria-hidden="true"
            className="h-2 w-2 rounded-full bg-[var(--accent-crimson)]"
          />
          <span className="text-xs font-medium text-[var(--text-primary)]">
            Backend Not Connected
          </span>
        </div>
        <p className="mt-1.5 text-[11px] leading-relaxed text-[var(--text-muted)]">
          Frontend foundation running in Sample Preview Mode. API integration follows in the next phase.
        </p>
      </div>
    </div>
  );
}

export function Sidebar({ mobileOpen, onCloseMobile }: SidebarProps) {
  useEffect(() => {
    if (!mobileOpen) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onCloseMobile();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [mobileOpen, onCloseMobile]);

  return (
    <>
      {/* Desktop rail */}
      <aside
        aria-label="Sidebar"
        className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:flex lg:w-64 lg:flex-col lg:border-r lg:border-[var(--border-subtle)] lg:bg-[var(--bg-sidebar)]"
      >
        <SidebarBrand />
        <div className="flex-1 overflow-y-auto">
          <Navigation />
        </div>
        <SidebarFooter />
      </aside>

      {/* Mobile drawer */}
      {mobileOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation menu">
          <button
            type="button"
            aria-label="Close navigation menu"
            onClick={onCloseMobile}
            className="fixed inset-0 bg-black/75"
          />
          <aside className="relative z-10 flex h-full w-72 max-w-[85vw] flex-col border-r border-[var(--border-default)] bg-[var(--bg-sidebar)]">
            <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pr-3">
              <div className="flex-1">
                <SidebarBrand />
              </div>
              <button
                type="button"
                onClick={onCloseMobile}
                aria-label="Close menu"
                className="rounded-md p-2 text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] hover:text-[var(--text-primary)]"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto">
              <Navigation onNavigate={onCloseMobile} />
            </div>
            <SidebarFooter />
          </aside>
        </div>
      ) : null}
    </>
  );
}
