export type InfluencerPlatform =
  | "YouTube"
  | "TikTok"
  | "Instagram"
  | "LinkedIn"
  | "Newsletter"
  | "Podcast";

export type InfluencerStatus = "Active" | "Paused" | "Expired";

export type AttributionStats = {
  clicks: number;
  signups: number;
  paid: number;
  revenue: number;
  lastClickAt: string;
};

export type AttributionInfluencer = {
  id: string;
  name: string;
  platform: InfluencerPlatform;
  accountId: string;
  refCode: string;
  status: InfluencerStatus;
  trackingUrl: string;
  campaign: string;
  audience: string;
  offer: string;
  payoutModel: string;
  notes: string;
  createdAt: string;
  expiresAt: string;
  stats: AttributionStats;
};

export const LANDING_BASE_URL = "https://www.prospectingengine.ai/";

export function buildTrackingUrl(refCode: string): string {
  return `${LANDING_BASE_URL}?ref=${encodeURIComponent(refCode)}`;
}

export const SEED_INFLUENCERS: AttributionInfluencer[] = [
  {
    id: "inf-001",
    name: "Maya Reynolds",
    platform: "YouTube",
    accountId: "acct_creator_001",
    refCode: "maya_fit_lab",
    status: "Active",
    trackingUrl: buildTrackingUrl("maya_fit_lab"),
    campaign: "Creator Partnership Launch",
    audience: "Fitness coaches and gym owners",
    offer: "Lead engine trial",
    payoutModel: "$50 per paid signup",
    notes: "Strong channel fit. Audience responds well to tools that save time on prospecting.",
    createdAt: "2026-01-25T05:19:17-06:00",
    expiresAt: "2026-06-30T23:59:59-05:00",
    stats: {
      clicks: 428,
      signups: 61,
      paid: 12,
      revenue: 3588,
      lastClickAt: "2026-04-19T14:22:00-05:00",
    },
  },
  {
    id: "inf-002",
    name: "Ethan Brooks",
    platform: "YouTube",
    accountId: "acct_creator_002",
    refCode: "ethan_garage_1",
    status: "Active",
    trackingUrl: buildTrackingUrl("ethan_garage_1"),
    campaign: "Creator Partnership Launch",
    audience: "Home gym owners and fitness creators",
    offer: "Lead engine trial",
    payoutModel: "$50 per paid signup",
    notes: "High intent audience. Best performance came from workflow/productivity angle.",
    createdAt: "2026-01-28T09:42:11-06:00",
    expiresAt: "2026-06-30T23:59:59-05:00",
    stats: {
      clicks: 317,
      signups: 43,
      paid: 7,
      revenue: 2093,
      lastClickAt: "2026-04-18T16:10:00-05:00",
    },
  },
  {
    id: "inf-003",
    name: "Ari Morgan",
    platform: "TikTok",
    accountId: "acct_creator_003",
    refCode: "ari_glow_tok",
    status: "Active",
    trackingUrl: buildTrackingUrl("ari_glow_tok"),
    campaign: "Beauty Creator Referral Sprint",
    audience: "Beauty founders and skincare creators",
    offer: "Outbound campaign audit",
    payoutModel: "15% first-month revenue share",
    notes: "Large click volume. Conversion depends heavily on landing-page clarity.",
    createdAt: "2026-02-02T11:08:43-06:00",
    expiresAt: "2026-07-15T23:59:59-05:00",
    stats: {
      clicks: 612,
      signups: 78,
      paid: 11,
      revenue: 3289,
      lastClickAt: "2026-04-20T10:35:00-05:00",
    },
  },
  {
    id: "inf-004",
    name: "Priya Desai",
    platform: "LinkedIn",
    accountId: "acct_creator_004",
    refCode: "priya_auto_ai",
    status: "Active",
    trackingUrl: buildTrackingUrl("priya_auto_ai"),
    campaign: "AI Operator Partner Campaign",
    audience: "Operators, founders, and automation consultants",
    offer: "Prospecting system walkthrough",
    payoutModel: "$75 per paid signup",
    notes: "Best paid conversion rate. Audience is closest to the core Prospect Engine buyer.",
    createdAt: "2026-02-08T08:31:22-06:00",
    expiresAt: "2026-08-01T23:59:59-05:00",
    stats: {
      clicks: 295,
      signups: 54,
      paid: 14,
      revenue: 4186,
      lastClickAt: "2026-04-20T12:48:00-05:00",
    },
  },
  {
    id: "inf-005",
    name: "Derek Hall",
    platform: "Instagram",
    accountId: "acct_creator_005",
    refCode: "derek_weekend",
    status: "Active",
    trackingUrl: buildTrackingUrl("derek_weekend"),
    campaign: "Travel Creator Referral Test",
    audience: "Travel creators and local experience operators",
    offer: "Lead list sample pack",
    payoutModel: "$40 per paid signup",
    notes: "Moderate volume, but useful for testing non-core creator verticals.",
    createdAt: "2026-02-14T13:04:09-06:00",
    expiresAt: "2026-06-15T23:59:59-05:00",
    stats: {
      clicks: 184,
      signups: 19,
      paid: 4,
      revenue: 1196,
      lastClickAt: "2026-04-16T09:18:00-05:00",
    },
  },
  {
    id: "inf-006",
    name: "Rachel Kim",
    platform: "Newsletter",
    accountId: "acct_creator_006",
    refCode: "rachel_budget",
    status: "Active",
    trackingUrl: buildTrackingUrl("rachel_budget"),
    campaign: "Finance Newsletter Partner",
    audience: "Finance creators and solo business owners",
    offer: "AI prospecting workflow",
    payoutModel: "$50 per paid signup",
    notes: "Email audience converts better than expected. Good candidate for longer-term partner program.",
    createdAt: "2026-02-21T07:56:31-06:00",
    expiresAt: "2026-09-01T23:59:59-05:00",
    stats: {
      clicks: 263,
      signups: 35,
      paid: 6,
      revenue: 1794,
      lastClickAt: "2026-04-17T15:41:00-05:00",
    },
  },
  {
    id: "inf-007",
    name: "Tyler Bennett",
    platform: "YouTube",
    accountId: "acct_creator_007",
    refCode: "tyler_clean_ops",
    status: "Active",
    trackingUrl: buildTrackingUrl("tyler_clean_ops"),
    campaign: "Home Services Operator Campaign",
    audience: "Cleaning business owners and home-service operators",
    offer: "Done-for-you prospecting campaign",
    payoutModel: "$60 per paid signup",
    notes: "Smaller audience, but very relevant for service-business outbound use cases.",
    createdAt: "2026-03-01T10:17:45-06:00",
    expiresAt: "2026-08-31T23:59:59-05:00",
    stats: {
      clicks: 151,
      signups: 22,
      paid: 3,
      revenue: 897,
      lastClickAt: "2026-04-13T18:26:00-05:00",
    },
  },
  {
    id: "inf-008",
    name: "Natalie Brooks",
    platform: "YouTube",
    accountId: "acct_creator_008",
    refCode: "natalie_travel",
    status: "Active",
    trackingUrl: buildTrackingUrl("natalie_travel"),
    campaign: "Travel Creator Referral Test",
    audience: "Travel creators, hotels, and local tourism operators",
    offer: "Creator outreach list sample",
    payoutModel: "$40 per paid signup",
    notes: "Strong click volume and broad reach. Buyer intent is mixed.",
    createdAt: "2026-03-05T12:44:19-06:00",
    expiresAt: "2026-07-31T23:59:59-05:00",
    stats: {
      clicks: 407,
      signups: 52,
      paid: 8,
      revenue: 2392,
      lastClickAt: "2026-04-20T08:52:00-05:00",
    },
  },
  {
    id: "inf-009",
    name: "Julian Ross",
    platform: "Podcast",
    accountId: "acct_creator_009",
    refCode: "julian_money_map",
    status: "Paused",
    trackingUrl: buildTrackingUrl("julian_money_map"),
    campaign: "Finance Creator Referral Test",
    audience: "Side-hustle builders and small business owners",
    offer: "Lead engine trial",
    payoutModel: "$50 per paid signup",
    notes: "Paused while messaging is adjusted. Low volume but one paid conversion.",
    createdAt: "2026-03-12T16:29:03-05:00",
    expiresAt: "2026-06-01T23:59:59-05:00",
    stats: {
      clicks: 96,
      signups: 8,
      paid: 1,
      revenue: 299,
      lastClickAt: "2026-04-05T11:09:00-05:00",
    },
  },
  {
    id: "inf-010",
    name: "Grant Miles",
    platform: "Instagram",
    accountId: "acct_creator_010",
    refCode: "grant_lawn_ops",
    status: "Expired",
    trackingUrl: buildTrackingUrl("grant_lawn_ops"),
    campaign: "Home Services Operator Campaign",
    audience: "Landscaping and lawn-care operators",
    offer: "Done-for-you prospecting campaign",
    payoutModel: "$60 per paid signup",
    notes: "Expired after low conversion. Useful comparison against stronger partner channels.",
    createdAt: "2026-01-30T14:11:58-06:00",
    expiresAt: "2026-03-31T23:59:59-05:00",
    stats: {
      clicks: 74,
      signups: 5,
      paid: 0,
      revenue: 0,
      lastClickAt: "2026-03-28T13:45:00-05:00",
    },
  },
];

export function cloneSeedInfluencers(): AttributionInfluencer[] {
  return SEED_INFLUENCERS.map((influencer) => ({
    ...influencer,
    stats: { ...influencer.stats },
  }));
}

export function getAttributionTotals(influencers: AttributionInfluencer[]) {
  const clicks = influencers.reduce((sum, influencer) => sum + influencer.stats.clicks, 0);
  const signups = influencers.reduce((sum, influencer) => sum + influencer.stats.signups, 0);
  const paid = influencers.reduce((sum, influencer) => sum + influencer.stats.paid, 0);
  const revenue = influencers.reduce((sum, influencer) => sum + influencer.stats.revenue, 0);

  return {
    clicks,
    signups,
    paid,
    revenue,
    signupRate: clicks ? Math.round((signups / clicks) * 1000) / 10 : 0,
    paidRate: signups ? Math.round((paid / signups) * 1000) / 10 : 0,
  };
}

export function normalizeRefCode(value: string): string {
  return value
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9_-]+/g, "_")
    .replace(/_+/g, "_")
    .replace(/^_+|_+$/g, "");
}
