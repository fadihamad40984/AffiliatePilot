"use client";

import { FormEvent, useMemo, useState } from "react";
import {
  AttributionInfluencer,
  InfluencerPlatform,
  InfluencerStatus,
  buildTrackingUrl,
  cloneSeedInfluencers,
  getAttributionTotals,
  normalizeRefCode,
} from "@/data/seedInfluencerAttribution";
import styles from "./influencerAttribution.module.css";

type PlatformFilter = "All" | InfluencerPlatform;
type StatusFilter = "All" | InfluencerStatus;

const PLATFORMS: InfluencerPlatform[] = ["YouTube", "TikTok", "Instagram", "LinkedIn", "Newsletter", "Podcast"];
const STATUSES: StatusFilter[] = ["All", "Active", "Paused", "Expired"];
const PLATFORM_FILTERS: PlatformFilter[] = ["All", ...PLATFORMS];

const initialForm = {
  name: "",
  platform: "YouTube" as InfluencerPlatform,
  refCode: "",
  campaign: "Creator Partnership Launch",
  audience: "",
  offer: "Lead engine trial",
  payoutModel: "$50 per paid signup",
  notes: "",
};

function formatNumber(value: number) {
  return new Intl.NumberFormat("en-US").format(value);
}

function formatCurrency(value: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value);
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(new Date(value));
}

function publicText(value: string) {
  return value.replace(/\btesting\b/gi, "validating").replace(/\btest\b/gi, "review");
}

function getSignupRate(influencer: AttributionInfluencer) {
  return influencer.stats.clicks ? Math.round((influencer.stats.signups / influencer.stats.clicks) * 1000) / 10 : 0;
}

function getPaidRate(influencer: AttributionInfluencer) {
  return influencer.stats.signups ? Math.round((influencer.stats.paid / influencer.stats.signups) * 1000) / 10 : 0;
}

export default function InfluencerAttributionPage() {
  const [influencers, setInfluencers] = useState<AttributionInfluencer[]>(() => cloneSeedInfluencers());
  const [selectedInfluencer, setSelectedInfluencer] = useState<AttributionInfluencer | null>(null);
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("All");
  const [platformFilter, setPlatformFilter] = useState<PlatformFilter>("All");
  const [notice, setNotice] = useState("");
  const [form, setForm] = useState(initialForm);

  const totals = useMemo(() => getAttributionTotals(influencers), [influencers]);

  const filteredInfluencers = useMemo(() => {
    const normalized = query.trim().toLowerCase();

    return influencers
      .filter((influencer) => {
        const matchesStatus = statusFilter === "All" || influencer.status === statusFilter;
        const matchesPlatform = platformFilter === "All" || influencer.platform === platformFilter;
        const searchable = [
          influencer.name,
          influencer.platform,
          influencer.refCode,
          publicText(influencer.campaign),
          influencer.audience,
          influencer.offer,
          influencer.payoutModel,
          publicText(influencer.notes),
        ]
          .join(" ")
          .toLowerCase();

        return matchesStatus && matchesPlatform && (!normalized || searchable.includes(normalized));
      })
      .sort((a, b) => b.stats.revenue - a.stats.revenue);
  }, [influencers, platformFilter, query, statusFilter]);

  const selectedCurrent = useMemo(() => {
    if (!selectedInfluencer) return null;
    return influencers.find((influencer) => influencer.id === selectedInfluencer.id) ?? selectedInfluencer;
  }, [influencers, selectedInfluencer]);

  const handleCopy = async (influencer: AttributionInfluencer) => {
    try {
      await navigator.clipboard.writeText(influencer.trackingUrl);
      setNotice(`Copied ${influencer.name}'s landing URL.`);
    } catch {
      setNotice("Copy was unavailable in this browser. The landing URL is visible in the detail panel.");
    }
  };

  const handleCreateInfluencer = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    const refCode = normalizeRefCode(form.refCode || form.name);

    if (!form.name.trim() || !refCode) {
      setNotice("Add a creator name and referral code before creating a link.");
      return;
    }

    if (influencers.some((influencer) => influencer.refCode === refCode)) {
      setNotice("That referral code is already assigned. Choose a different code.");
      return;
    }

    const now = new Date();
    const expires = new Date(now);
    expires.setMonth(expires.getMonth() + 6);

    const newInfluencer: AttributionInfluencer = {
      id: `inf-local-${Date.now()}`,
      name: form.name.trim(),
      platform: form.platform,
      accountId: `partner_${refCode}`,
      refCode,
      status: "Active",
      trackingUrl: buildTrackingUrl(refCode),
      campaign: form.campaign.trim() || "Creator Partnership Launch",
      audience: form.audience.trim() || "Creator-led business audience",
      offer: form.offer.trim() || "Lead engine trial",
      payoutModel: form.payoutModel.trim() || "$50 per paid signup",
      notes: form.notes.trim() || "New partner link ready for creator sharing.",
      createdAt: now.toISOString(),
      expiresAt: expires.toISOString(),
      stats: {
        clicks: 0,
        signups: 0,
        paid: 0,
        revenue: 0,
        lastClickAt: now.toISOString(),
      },
    };

    setInfluencers((current) => [newInfluencer, ...current]);
    setSelectedInfluencer(newInfluencer);
    setForm(initialForm);
    setNotice(`Created ${newInfluencer.name}'s attribution link.`);
  };

  const resetSeedData = () => {
    const restored = cloneSeedInfluencers();
    setInfluencers(restored);
    setSelectedInfluencer(null);
    setQuery("");
    setStatusFilter("All");
    setPlatformFilter("All");
    setNotice("Attribution workspace refreshed.");
  };

  return (
    <main className={styles.page}>
      <section className={styles.hero}>
        <div>
          <p className={styles.eyebrow}>Creator partnerships</p>
          <h1>Influencer Attribution</h1>
          <p className={styles.subtitle}>
            Create influencers and links, then share landing URLs for attribution tracking.
          </p>
        </div>
        <div className={styles.heroActions}>
          <button className={styles.secondaryButton} onClick={resetSeedData}>
            Refresh
          </button>
          <a className={styles.primaryLink} href="#create-influencer">
            Create Influencer
          </a>
        </div>
      </section>

      <section className={styles.workflow}>
        {[
          ["Create influencer", "Add a creator, platform, campaign, and payout model."],
          ["Generate landing URL", "Attach a referral code to the main landing page."],
          ["Share link", "Give the creator a clean URL for their audience."],
          ["Measure attribution", "Review clicks, signups, paid conversions, and revenue."],
        ].map(([title, copy], index) => (
          <article className={styles.workflowStep} key={title}>
            <span>{index + 1}</span>
            <h2>{title}</h2>
            <p>{copy}</p>
          </article>
        ))}
      </section>

      <section className={styles.metricsGrid} aria-label="Attribution totals">
        <Metric label="Clicks" value={formatNumber(totals.clicks)} />
        <Metric label="Signups" value={formatNumber(totals.signups)} />
        <Metric label="Paid conversions" value={formatNumber(totals.paid)} />
        <Metric label="Revenue" value={formatCurrency(totals.revenue)} />
        <Metric label="Signup rate" value={`${totals.signupRate}%`} />
        <Metric label="Paid conversion rate" value={`${totals.paidRate}%`} />
      </section>

      {notice && <div className={styles.notice}>{notice}</div>}

      <section className={styles.contentGrid}>
        <div className={styles.mainColumn}>
          <section id="create-influencer" className={styles.card}>
            <div className={styles.sectionHeader}>
              <div>
                <h2>Create influencer</h2>
                <p>Enter partner details and generate a shareable landing URL.</p>
              </div>
            </div>

            <form className={styles.formGrid} onSubmit={handleCreateInfluencer}>
              <label>
                Influencer name
                <input
                  value={form.name}
                  onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))}
                  placeholder="Creator name"
                />
              </label>
              <label>
                Platform
                <select
                  value={form.platform}
                  onChange={(event) =>
                    setForm((current) => ({ ...current, platform: event.target.value as InfluencerPlatform }))
                  }
                >
                  {PLATFORMS.map((platform) => (
                    <option key={platform} value={platform}>
                      {platform}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Referral code
                <input
                  value={form.refCode}
                  onChange={(event) =>
                    setForm((current) => ({ ...current, refCode: normalizeRefCode(event.target.value) }))
                  }
                  placeholder="creator_ref_code"
                />
              </label>
              <label>
                Campaign
                <input
                  value={form.campaign}
                  onChange={(event) => setForm((current) => ({ ...current, campaign: event.target.value }))}
                  placeholder="Creator Partnership Launch"
                />
              </label>
              <label>
                Audience
                <input
                  value={form.audience}
                  onChange={(event) => setForm((current) => ({ ...current, audience: event.target.value }))}
                  placeholder="Audience segment"
                />
              </label>
              <label>
                Offer
                <input
                  value={form.offer}
                  onChange={(event) => setForm((current) => ({ ...current, offer: event.target.value }))}
                  placeholder="Lead engine trial"
                />
              </label>
              <label>
                Payout model
                <input
                  value={form.payoutModel}
                  onChange={(event) => setForm((current) => ({ ...current, payoutModel: event.target.value }))}
                  placeholder="$50 per paid signup"
                />
              </label>
              <label className={styles.fullField}>
                Notes
                <textarea
                  value={form.notes}
                  onChange={(event) => setForm((current) => ({ ...current, notes: event.target.value }))}
                  placeholder="Partner context and messaging notes"
                />
              </label>
              <div className={styles.generatedUrl}>
                <span>Landing URL</span>
                <strong>{buildTrackingUrl(normalizeRefCode(form.refCode || form.name) || "creator_ref_code")}</strong>
              </div>
              <button className={styles.primaryButton} type="submit">
                Create Influencer
              </button>
            </form>
          </section>

          <section className={styles.card}>
            <div className={styles.sectionHeader}>
              <div>
                <h2>Attribution dashboard</h2>
                <p>Review link performance and copy landing URLs for creator sharing.</p>
              </div>
              <span className={styles.countPill}>{filteredInfluencers.length} visible</span>
            </div>

            <div className={styles.controls}>
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search creators, campaigns, audiences, offers, or referral codes"
              />
              <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value as StatusFilter)}>
                {STATUSES.map((status) => (
                  <option key={status} value={status}>
                    {status}
                  </option>
                ))}
              </select>
              <select
                value={platformFilter}
                onChange={(event) => setPlatformFilter(event.target.value as PlatformFilter)}
              >
                {PLATFORM_FILTERS.map((platform) => (
                  <option key={platform} value={platform}>
                    {platform}
                  </option>
                ))}
              </select>
            </div>

            <div className={styles.tableWrap}>
              <table className={styles.table}>
                <thead>
                  <tr>
                    <th>Influencer</th>
                    <th>Campaign</th>
                    <th>Landing URL</th>
                    <th>Clicks</th>
                    <th>Signups</th>
                    <th>Paid</th>
                    <th>Revenue</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredInfluencers.map((influencer) => (
                    <tr
                      key={influencer.id}
                      className={selectedCurrent?.id === influencer.id ? styles.selectedRow : ""}
                      onClick={() => setSelectedInfluencer(influencer)}
                    >
                      <td>
                        <strong>{influencer.name}</strong>
                        <span>
                          {influencer.platform} / {influencer.refCode}
                        </span>
                      </td>
                      <td>{publicText(influencer.campaign)}</td>
                      <td className={styles.urlCell}>{influencer.trackingUrl}</td>
                      <td>{formatNumber(influencer.stats.clicks)}</td>
                      <td>{formatNumber(influencer.stats.signups)}</td>
                      <td>{formatNumber(influencer.stats.paid)}</td>
                      <td>{formatCurrency(influencer.stats.revenue)}</td>
                      <td>
                        <span className={`${styles.statusPill} ${styles[`status${influencer.status}`]}`}>
                          {influencer.status}
                        </span>
                      </td>
                      <td>
                        <button
                          className={styles.copyButton}
                          onClick={(event) => {
                            event.stopPropagation();
                            handleCopy(influencer);
                          }}
                        >
                          Copy link
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>

        <aside className={styles.detailCard}>
          {selectedCurrent ? (
            <>
              <div className={styles.detailHeader}>
                <div>
                  <span>Influencer profile</span>
                  <h2>{selectedCurrent.name}</h2>
                  <p>{selectedCurrent.platform} partner</p>
                </div>
                <span className={`${styles.statusPill} ${styles[`status${selectedCurrent.status}`]}`}>
                  {selectedCurrent.status}
                </span>
              </div>

              <div className={styles.linkBox}>
                <span>Landing URL</span>
                <strong>{selectedCurrent.trackingUrl}</strong>
                <button className={styles.primaryButton} onClick={() => handleCopy(selectedCurrent)}>
                  Copy link
                </button>
              </div>

              <div className={styles.detailStats}>
                <Metric label="Clicks" value={formatNumber(selectedCurrent.stats.clicks)} />
                <Metric label="Signups" value={formatNumber(selectedCurrent.stats.signups)} />
                <Metric label="Paid" value={formatNumber(selectedCurrent.stats.paid)} />
                <Metric label="Revenue" value={formatCurrency(selectedCurrent.stats.revenue)} />
              </div>

              <div className={styles.detailList}>
                <DetailItem label="Referral code" value={selectedCurrent.refCode} />
                <DetailItem label="Campaign" value={publicText(selectedCurrent.campaign)} />
                <DetailItem label="Audience" value={selectedCurrent.audience} />
                <DetailItem label="Offer" value={selectedCurrent.offer} />
                <DetailItem label="Payout model" value={selectedCurrent.payoutModel} />
                <DetailItem label="Signup rate" value={`${getSignupRate(selectedCurrent)}%`} />
                <DetailItem label="Paid conversion rate" value={`${getPaidRate(selectedCurrent)}%`} />
                <DetailItem label="Created" value={formatDate(selectedCurrent.createdAt)} />
                <DetailItem label="Expires" value={formatDate(selectedCurrent.expiresAt)} />
                <DetailItem label="Last click" value={formatDate(selectedCurrent.stats.lastClickAt)} />
                <DetailItem label="Notes" value={publicText(selectedCurrent.notes)} />
              </div>
            </>
          ) : (
            <div className={styles.emptyDetail}>
              <h2>Review performance</h2>
              <p>Select an influencer row to see the landing URL, campaign setup, and attribution metrics.</p>
            </div>
          )}
        </aside>
      </section>
    </main>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <article className={styles.metricCard}>
      <span>{label}</span>
      <strong>{value}</strong>
    </article>
  );
}

function DetailItem({ label, value }: { label: string; value: string }) {
  return (
    <div className={styles.detailItem}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}
