export type DiscoveryProgressStep = {
  step: number;
  label: string;
  detail: string;
  durationMs: number;
};

export const DISCOVERY_PROGRESS_STEPS: DiscoveryProgressStep[] = [
  {
    step: 1,
    label: "Searching YouTube channels",
    detail: "Matching creators by category and channel keywords.",
    durationMs: 700,
  },
  {
    step: 2,
    label: "Pulling channel metadata",
    detail: "Reading channel names, subscriber counts, niches, and public profile fields.",
    durationMs: 700,
  },
  {
    step: 3,
    label: "Checking descriptions",
    detail: "Looking for public business emails and contact language in channel descriptions.",
    durationMs: 800,
  },
  {
    step: 4,
    label: "Checking linked websites",
    detail: "Reviewing creator websites for contact pages, media kit pages, and business inquiry emails.",
    durationMs: 900,
  },
  {
    step: 5,
    label: "Scoring creator fit",
    detail: "Ranking creators by niche match, contact quality, and outreach readiness.",
    durationMs: 700,
  },
  {
    step: 6,
    label: "Preparing outreach list",
    detail: "Formatting contacts for CSV export and campaign review.",
    durationMs: 600,
  },
  {
    step: 7,
    label: "Discovery complete",
    detail: "Creator leads are ready for review.",
    durationMs: 400,
  },
];
