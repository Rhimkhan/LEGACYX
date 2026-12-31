import type { Metadata } from "next";
import { SettingsClient } from "@/components/settings/SettingsClient";
import { SampleDataBanner } from "@/components/ui/SampleDataBanner";

export const metadata: Metadata = {
  title: "Settings",
};

export default function SettingsPage() {
  return (
    <div className="space-y-6">
      <SampleDataBanner context="Settings controls below represent planned platform security policies and sandbox defaults. Toggles operate in local UI preview state only." />
      <SettingsClient />
    </div>
  );
}
