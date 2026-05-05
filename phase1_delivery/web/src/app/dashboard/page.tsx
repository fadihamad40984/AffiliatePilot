"use client";

import { useMemo, useState } from "react";
import {
  DISCOVERY_CATEGORIES,
  DiscoveryCategory,
  resolveDiscoveryCategory,
} from "@/data/demoDiscoveryCategories";
import { DISCOVERY_PROGRESS_STEPS } from "@/data/demoDiscoveryProgress";
import {
  CSV_COLUMNS,
  DemoCreatorLead,
  LeadStatus,
  getLeadsForCategory,
} from "@/data/demoCreatorLeads";
import styles from "./simple.module.css";

type RunStatus = "Idle" | "Running" | "Completed" | "Error";
type StatusFilter = "All" | LeadStatus;

const STATUS_FILTERS: StatusFilter[] = ["All", "Ready", "Needs Review", "Missing Email"];
const MAX_RESULTS = 25;
const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

function formatNumber(value: number) {
  return new Intl.NumberFormat("en-US").format(value);
}

function escapeCsvValue(value: string | number) {
  const stringValue = String(value ?? "");
  if (/[",\n\r]/.test(stringValue)) {
    return `"${stringValue.replace(/"/g, '""')}"`;
  }
  return stringValue;
}

function generateCsv(records: DemoCreatorLead[]) {
  const header = CSV_COLUMNS.join(",");
  const rows = records.map((record) =>
    CSV_COLUMNS.map((column) => escapeCsvValue(record[column])).join(",")
  );

  return [header, ...rows].join("\r\n");
}

function downloadCsv(records: DemoCreatorLead[]) {
  const blob = new Blob([generateCsv(records)], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = "creator-leads-export.csv";
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export default function DashboardPage() {
  const [categoryInput, setCategoryInput] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<DiscoveryCategory | undefined>();
  const [runStatus, setRunStatus] = useState<RunStatus>("Idle");
  const [activeProgressStep, setActiveProgressStep] = useState<number | null>(null);
  const [completedProgressSteps, setCompletedProgressSteps] = useState<number[]>([]);
  const [records, setRecords] = useState<DemoCreatorLead[]>([]);
  const [resultSearch, setResultSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("All");
  const [selectedLead, setSelectedLead] = useState<DemoCreatorLead | null>(null);
  const [notification, setNotification] = useState("");
  const [maxResults] = useState(MAX_RESULTS);

  const visibleRecords = useMemo(() => {
    const query = resultSearch.trim().toLowerCase();

    return records.filter((record) => {
      const matchesStatus = statusFilter === "All" || record.status === statusFilter;
      const matchesSearch =
        !query ||
        [
          record.channelName,
          record.creatorName,
          record.businessName,
          record.niche,
          record.email,
          record.contactSource,
          record.reasonFound,
          record.notes,
        ].some((value) => value.toLowerCase().includes(query));

      return matchesStatus && matchesSearch;
    });
  }, [records, resultSearch, statusFilter]);

  const metrics = useMemo(() => {
    const channelsScanned = records.length;
    const contactsFound = records.filter((record) => record.email).length;
    const emailFoundRate = records.length ? Math.round((contactsFound / records.length) * 100) : 0;
    const readyForOutreach = records.filter((record) => record.status === "Ready").length;
    const needsReview = records.filter((record) => record.status === "Needs Review").length;
    const queuedToInstantly = records.filter((record) => record.instantlyStatus === "Queued").length;

    return {
      channelsScanned,
      contactsFound,
      emailFoundRate,
      readyForOutreach,
      needsReview,
      queuedToInstantly,
    };
  }, [records]);

  const selectedLeadCurrent = useMemo(() => {
    if (!selectedLead) return null;
    return records.find((record) => record.id === selectedLead.id) ?? selectedLead;
  }, [records, selectedLead]);

  const handleCategorySelect = (category: DiscoveryCategory) => {
    setCategoryInput(category.label);
    setSelectedCategory(category);
    setNotification("");
  };

  const startDiscovery = async () => {
    const typedCategory = categoryInput.trim() ? resolveDiscoveryCategory(categoryInput) : undefined;
    const category = typedCategory ?? (!categoryInput.trim() ? selectedCategory : undefined);

    if (!category) {
      setRunStatus("Error");
      setNotification("No prepared discovery set found. Choose one of the available categories below.");
      setRecords([]);
      setSelectedLead(null);
      setActiveProgressStep(null);
      setCompletedProgressSteps([]);
      return;
    }

    setSelectedCategory(category);
    setRunStatus("Running");
    setNotification("");
    setRecords([]);
    setResultSearch("");
    setStatusFilter("All");
    setSelectedLead(null);
    setActiveProgressStep(null);
    setCompletedProgressSteps([]);

    for (const progressStep of DISCOVERY_PROGRESS_STEPS) {
      setActiveProgressStep(progressStep.step);
      await sleep(progressStep.durationMs);
      setCompletedProgressSteps((current) => [...current, progressStep.step]);
    }

    const categoryRecords = getLeadsForCategory(category.id, maxResults);
    setRecords(categoryRecords);
    setRunStatus("Completed");
    setActiveProgressStep(null);
    setNotification(`${category.label} discovery completed with ${categoryRecords.length} creator leads ready for review.`);
  };

  const refreshDashboard = () => {
    setNotification("");
    setResultSearch("");
    setStatusFilter("All");
    setSelectedLead(null);
    setActiveProgressStep(null);
    setCompletedProgressSteps([]);

    if (!selectedCategory) {
      setRunStatus("Idle");
      setRecords([]);
      setCategoryInput("");
      return;
    }

    const refreshedRecords = getLeadsForCategory(selectedCategory.id, maxResults);
    setRecords(refreshedRecords);
    setRunStatus(refreshedRecords.length ? "Completed" : "Idle");
  };

  const pushToInstantly = () => {
    const eligibleIds = records
      .filter((record) => record.status === "Ready" && record.email && record.instantlyStatus !== "Queued")
      .map((record) => record.id);

    if (!eligibleIds.length) {
      setNotification("No outreach-ready contacts available to queue.");
      return;
    }

    setRecords((current) =>
      current.map((record) =>
        eligibleIds.includes(record.id) ? { ...record, instantlyStatus: "Queued" } : record
      )
    );
    setNotification(`Queued ${eligibleIds.length} contacts to Creator Partnership Outreach.`);
  };

  const exportVisibleRecords = () => {
    if (!visibleRecords.length) {
      setNotification("No records available to export.");
      return;
    }

    downloadCsv(visibleRecords);
    setNotification(`Exported ${visibleRecords.length} visible records.`);
  };

  const markAsReviewed = () => {
    if (!selectedLeadCurrent || selectedLeadCurrent.status !== "Needs Review") return;

    setRecords((current) =>
      current.map((record) =>
        record.id === selectedLeadCurrent.id ? { ...record, status: "Ready" } : record
      )
    );
    setSelectedLead({ ...selectedLeadCurrent, status: "Ready" });
    setNotification(`${selectedLeadCurrent.channelName} marked as ready for outreach.`);
  };

  return (
    <main className={styles.container}>
      <section className={styles.hero}>
        <div>
          <p className={styles.eyebrow}>Portfolio product</p>
          <h1>Creator Lead Discovery</h1>
          <p className={styles.subtitle}>
            Find YouTube creators with public contact paths, creator fit signals, and outreach-ready lead data.
          </p>
        </div>
        <div className={styles.headerActions}>
          <button className={styles.secondaryButton} onClick={refreshDashboard} disabled={runStatus === "Running"}>
            Refresh
          </button>
          <button
            className={styles.secondaryButton}
            onClick={exportVisibleRecords}
            disabled={runStatus === "Running" || !visibleRecords.length}
          >
            Export CSV
          </button>
          <button
            className={styles.accentButton}
            onClick={pushToInstantly}
            disabled={runStatus === "Running" || !records.length}
          >
            Push to Instantly
          </button>
        </div>
      </section>

      <section className={styles.discoveryPanel}>
        <div className={styles.panelHeader}>
          <div>
            <h2>Choose a discovery category</h2>
            <p>keyword/category to YouTube creator discovery to outreach-ready lead list</p>
          </div>
          <span className={`${styles.runPill} ${styles[`run${runStatus}`]}`}>{runStatus}</span>
        </div>

        <div className={styles.categoryGrid}>
          {DISCOVERY_CATEGORIES.map((category) => (
            <button
              key={category.id}
              className={`${styles.categoryChip} ${selectedCategory?.id === category.id ? styles.categoryChipActive : ""}`}
              onClick={() => handleCategorySelect(category)}
              disabled={runStatus === "Running"}
            >
              {category.label}
            </button>
          ))}
        </div>

        <div className={styles.searchRow}>
          <input
            className={styles.categoryInput}
            value={categoryInput}
            onChange={(event) => {
              setCategoryInput(event.target.value);
              setNotification("");
            }}
            placeholder="Type a supported category or alias, such as fitness, real estate, beauty, ai..."
            disabled={runStatus === "Running"}
          />
          <button className={styles.primaryButton} onClick={startDiscovery} disabled={runStatus === "Running"}>
            {runStatus === "Running" ? "Running Discovery" : "Start Discovery"}
          </button>
        </div>

        {notification && (
          <div className={runStatus === "Error" ? styles.alertError : styles.alertInfo}>{notification}</div>
        )}
      </section>

      <section className={styles.progressPanel}>
        <div className={styles.panelHeader}>
          <div>
            <h2>Run status and progress</h2>
            <p>{selectedCategory ? selectedCategory.label : "No discovery run selected."}</p>
          </div>
        </div>

        <div className={styles.progressTimeline}>
          {DISCOVERY_PROGRESS_STEPS.map((step) => {
            const isActive = activeProgressStep === step.step;
            const isComplete = completedProgressSteps.includes(step.step);

            return (
              <div
                key={step.step}
                className={`${styles.progressStep} ${isActive ? styles.progressActive : ""} ${
                  isComplete ? styles.progressComplete : ""
                }`}
              >
                <div className={styles.stepMarker}>{isComplete ? "OK" : step.step}</div>
                <div>
                  <h3>{step.label}</h3>
                  <p>{step.detail}</p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <section className={styles.metricsGrid} aria-label="Discovery metrics">
        <div className={styles.metricCard}>
          <span>Channels scanned</span>
          <strong>{formatNumber(metrics.channelsScanned)}</strong>
        </div>
        <div className={styles.metricCard}>
          <span>Contacts found</span>
          <strong>{formatNumber(metrics.contactsFound)}</strong>
        </div>
        <div className={styles.metricCard}>
          <span>Email found rate</span>
          <strong>{metrics.emailFoundRate}%</strong>
        </div>
        <div className={styles.metricCard}>
          <span>Ready for outreach</span>
          <strong>{formatNumber(metrics.readyForOutreach)}</strong>
        </div>
        <div className={styles.metricCard}>
          <span>Needs review</span>
          <strong>{formatNumber(metrics.needsReview)}</strong>
        </div>
        <div className={styles.metricCard}>
          <span>Queued to Instantly</span>
          <strong>{formatNumber(metrics.queuedToInstantly)}</strong>
        </div>
      </section>

      <section className={styles.resultsShell}>
        <div className={styles.resultsMain}>
          <div className={styles.resultsHeader}>
            <div>
              <h2>Creator lead results</h2>
              <p>
                {records.length
                  ? `${visibleRecords.length} of ${records.length} records visible`
                  : "No discovery run selected. Choose a category above to start."}
              </p>
            </div>
          </div>

          <div className={styles.controls}>
            <input
              className={styles.resultSearch}
              value={resultSearch}
              onChange={(event) => setResultSearch(event.target.value)}
              placeholder="Search loaded records by channel, creator, business, niche, email, source, or notes"
              disabled={!records.length || runStatus === "Running"}
            />
            <div className={styles.statusFilters}>
              {STATUS_FILTERS.map((filter) => (
                <button
                  key={filter}
                  className={statusFilter === filter ? styles.filterActive : styles.filterButton}
                  onClick={() => setStatusFilter(filter)}
                  disabled={!records.length || runStatus === "Running"}
                >
                  {filter}
                </button>
              ))}
            </div>
          </div>

          {!records.length ? (
            <div className={styles.emptyState}>
              <h3>No discovery run selected.</h3>
              <p>Choose a category above to start.</p>
            </div>
          ) : !visibleRecords.length ? (
            <div className={styles.emptyState}>
              <h3>No records available to export.</h3>
              <p>Adjust the search or status filter to view matching creator leads.</p>
            </div>
          ) : (
            <div className={styles.tableWrap}>
              <table className={styles.resultsTable}>
                <thead>
                  <tr>
                    <th>Channel</th>
                    <th>Creator</th>
                    <th>Niche</th>
                    <th>Subscribers</th>
                    <th>Avg views</th>
                    <th>Email</th>
                    <th>Contact source</th>
                    <th>Fit score</th>
                    <th>Status</th>
                    <th>Instantly status</th>
                  </tr>
                </thead>
                <tbody>
                  {visibleRecords.map((record) => (
                    <tr
                      key={record.id}
                      className={selectedLeadCurrent?.id === record.id ? styles.selectedRow : ""}
                      onClick={() => setSelectedLead(record)}
                    >
                      <td>
                        <strong>{record.channelName}</strong>
                        <span>{record.businessName}</span>
                      </td>
                      <td>{record.creatorName}</td>
                      <td>{record.niche}</td>
                      <td>{formatNumber(record.subscribers)}</td>
                      <td>{formatNumber(record.avgViews)}</td>
                      <td>{record.email || "Not found"}</td>
                      <td>{record.contactSource}</td>
                      <td>{record.fitScore}</td>
                      <td>
                        <span className={`${styles.statusPill} ${styles[`status${record.status.replace(/\s/g, "")}`]}`}>
                          {record.status}
                        </span>
                      </td>
                      <td>{record.instantlyStatus}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <aside className={styles.detailPanel}>
          {selectedLeadCurrent ? (
            <>
              <div className={styles.detailHeader}>
                <div>
                  <span>Lead detail</span>
                  <h2>{selectedLeadCurrent.channelName}</h2>
                </div>
                <button className={styles.closeButton} onClick={() => setSelectedLead(null)} aria-label="Close details">
                  x
                </button>
              </div>

              <div className={styles.detailGrid}>
                <DetailItem label="Channel" value={selectedLeadCurrent.channelName} />
                <DetailItem label="Creator" value={selectedLeadCurrent.creatorName} />
                <DetailItem label="Business" value={selectedLeadCurrent.businessName} />
                <DetailItem label="Niche" value={selectedLeadCurrent.niche} />
                <DetailItem label="Subscriber count" value={formatNumber(selectedLeadCurrent.subscribers)} />
                <DetailItem label="Average views" value={formatNumber(selectedLeadCurrent.avgViews)} />
                <DetailItem label="Engagement rate" value={selectedLeadCurrent.engagementRate} />
                <DetailItem label="Fit score" value={String(selectedLeadCurrent.fitScore)} />
                <DetailItem label="Contact source" value={selectedLeadCurrent.contactSource} />
                <DetailItem label="Email" value={selectedLeadCurrent.email || "Not found"} />
                <DetailLink label="Website" href={selectedLeadCurrent.websiteUrl} />
                <DetailLink label="YouTube URL" href={selectedLeadCurrent.youtubeUrl} />
                <DetailItem label="Reason found" value={selectedLeadCurrent.reasonFound} />
                <DetailItem label="Notes" value={selectedLeadCurrent.notes} />
                <DetailItem label="Status" value={selectedLeadCurrent.status} />
                <DetailItem label="Instantly status" value={selectedLeadCurrent.instantlyStatus} />
                <DetailItem label="Discovered date" value={selectedLeadCurrent.discoveredAt} />
              </div>

              {selectedLeadCurrent.status === "Needs Review" && (
                <button className={styles.primaryButton} onClick={markAsReviewed}>
                  Mark as Reviewed
                </button>
              )}
            </>
          ) : (
            <div className={styles.detailEmpty}>
              <h2>Lead detail</h2>
              <p>Click a creator lead to review contact paths, fit signals, and outreach status.</p>
            </div>
          )}
        </aside>
      </section>
    </main>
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

function DetailLink({ label, href }: { label: string; href: string }) {
  return (
    <div className={styles.detailItem}>
      <span>{label}</span>
      <a href={href} target="_blank" rel="noopener noreferrer">
        {href}
      </a>
    </div>
  );
}
