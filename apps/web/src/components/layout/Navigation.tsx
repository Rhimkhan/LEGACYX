"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  FileText,
  FlaskConical,
  FolderGit2,
  LayoutDashboard,
  Network,
  Settings,
  ShieldAlert,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  label: string;
  href: string;
  icon: LucideIcon;
  description: string;
}

export const NAV_ITEMS: NavItem[] = [
  {
    label: "Dashboard",
    href: "/",
    icon: LayoutDashboard,
    description: "Platform overview and sample metrics",
  },
  {
    label: "Repository Explorer",
    href: "/repositories",
    icon: FolderGit2,
    description: "Connected legacy repositories",
  },
  {
    label: "Architecture Graph",
    href: "/architecture",
    icon: Network,
    description: "Module dependencies and coupling",
  },
  {
    label: "Security Analysis",
    href: "/security",
    icon: ShieldAlert,
    description: "SAST, SCA, and secret findings",
  },
  {
    label: "Modernization Reports",
    href: "/reports",
    icon: FileText,
    description: "Evidence dossiers and plans",
  },
  {
    label: "Testing & Verification",
    href: "/verification",
    icon: FlaskConical,
    description: "Test suites and behavior diffs",
  },
  {
    label: "Settings",
    href: "/settings",
    icon: Settings,
    description: "Policies, runners, and GitHub",
  },
];

interface NavigationProps {
  onNavigate?: () => void;
}

export function Navigation({ onNavigate }: NavigationProps) {
  const pathname = usePathname();

  return (
    <nav aria-label="Main navigation" className="flex flex-col gap-1 px-3 py-4">
      <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--text-muted)]">
        Platform
      </p>
      {NAV_ITEMS.map((item) => {
        const Icon = item.icon;
        const isActive =
          item.href === "/"
            ? pathname === "/"
            : pathname === item.href || pathname.startsWith(`${item.href}/`);

        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onNavigate}
            aria-current={isActive ? "page" : undefined}
            className={`group relative flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors ${
              isActive
                ? "bg-[var(--accent-tint)] text-[var(--text-primary)]"
                : "text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] hover:text-[var(--text-primary)]"
            }`}
          >
            {isActive ? (
              <span
                aria-hidden="true"
                className="absolute left-0 top-1.5 bottom-1.5 w-0.5 rounded-full bg-[var(--accent-crimson)]"
              />
            ) : null}
            <Icon
              className={`h-4 w-4 shrink-0 ${
                isActive
                  ? "text-[#e07a88]"
                  : "text-[var(--text-muted)] group-hover:text-[var(--text-secondary)]"
              }`}
              aria-hidden="true"
            />
            <span className="truncate">{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );
}
