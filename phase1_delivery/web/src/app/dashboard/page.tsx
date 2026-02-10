'use client';

import { useState, useEffect } from 'react';
import { ReactNode } from 'react';
import styles from './simple.module.css';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'https://affiliatepilot.onrender.com';

interface Stats {
  total_youtubers: number;
  total_contacts: number;
  youtube_emails: number;
  website_emails: number;
  success_rate: number;
}

interface Projections {
  daily: {
    max_searches: number;
    max_channels: number;
    expected_emails: number;
  };
  weekly: {
    max_channels: number;
    expected_emails: number;
  };
  monthly: {
    expected_emails: number;
  };
  metrics: {
    current_success_rate: number;
  };
}

interface Progress {
  daily: {
    goal: number;
    actual: number;
    remaining: number;
    percentage: number;
    status: string;
  };
  weekly: {
    goal: number;
    actual: number;
    remaining: number;
    percentage: number;
    status: string;
  };
  monthly: {
    goal: number;
    actual: number;
    remaining: number;
    percentage: number;
    status: string;
  };
}

interface YouTuber {
  channel_id: string;
  channel_title: string;
  channel_url: string;
  subscribers: number;
  website_url: string | null;
  youtube_email: string | null;
  scraped_email: string | null;
  first_name: string | null;
  phone: string | null;
  business_name: string | null;
  email_source: string | null;
  discovered_at: string;
  has_contact: boolean;
}

interface DiscoveryRun {
  run_id: string;
  query: string;
  status: string;
  message: string;
  channels_found: number;
  contacts_found: number;
}

export default function DashboardPage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [projections, setProjections] = useState<Projections | null>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [youtubers, setYoutubers] = useState<YouTuber[]>([]);
  const [allYoutubers, setAllYoutubers] = useState<YouTuber[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  
  const [showDiscoveryForm, setShowDiscoveryForm] = useState(false);
  const [discoveryQuery, setDiscoveryQuery] = useState('');
  const [maxResults, setMaxResults] = useState(100);
  const [useExpansion, setUseExpansion] = useState(false);
  const [activeRuns, setActiveRuns] = useState<DiscoveryRun[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  
  // Instantly.ai campaigns
  const [campaigns, setCampaigns] = useState<Array<{id: string, name: string}>>([]);
  const [selectedCampaign, setSelectedCampaign] = useState<string>('');
  const [campaignsLoaded, setCampaignsLoaded] = useState(false);

  // Push to Instantly state
  const [showPushModal, setShowPushModal] = useState(false);
  const [pushCampaign, setPushCampaign] = useState<string>('');
  const [isPushing, setIsPushing] = useState(false);
  const [pushResult, setPushResult] = useState<{success: boolean; message: string; pushed: number} | null>(null);

  const fetchData = async () => {
    try {
      const statsRes = await fetch(`${API_BASE}/api/stats`);
      if (statsRes.ok) {
        const statsData = await statsRes.json();
        setStats(statsData);
      }

      const projectionsRes = await fetch(`${API_BASE}/api/projections`);
      if (projectionsRes.ok) {
        const projectionsData = await projectionsRes.json();
        if (projectionsData.success) {
          setProjections(projectionsData);
        }
      }

      const progressRes = await fetch(`${API_BASE}/api/progress`);
      if (progressRes.ok) {
        const progressData = await progressRes.json();
        if (progressData.success) {
          setProgress(progressData);
        }
      }

      const ytRes = await fetch(`${API_BASE}/api/youtubers`);
      if (ytRes.ok) {
        const ytData = await ytRes.json();
        setAllYoutubers(Array.isArray(ytData) ? ytData : []);
        setYoutubers(Array.isArray(ytData) ? ytData : []);
      }
      
      const runsRes = await fetch(`${API_BASE}/api/discovery/active`);
      if (runsRes.ok) {
        const runsData = await runsRes.json();
        setActiveRuns(Array.isArray(runsData) ? runsData : []);
        setIsRunning(runsData.length > 0);
      }
      
      // Fetch Instantly campaigns if not already loaded
      if (!campaignsLoaded) {
        try {
          const campaignsRes = await fetch(`${API_BASE}/api/instantly/campaigns`);
          if (campaignsRes.ok) {
            const campaignsData = await campaignsRes.json();
            if (campaignsData.success && Array.isArray(campaignsData.campaigns)) {
              setCampaigns(campaignsData.campaigns);
              setCampaignsLoaded(true);
            }
          }
        } catch (error) {
          console.error('Error fetching campaigns:', error);
        }
      }
    } catch (error) {
      console.error('Error fetching data:', error);
      setAllYoutubers([]);
      setYoutubers([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  // AUTO-REFRESH DISABLED - Uncomment below to re-enable
  // useEffect(() => {
  //   if (!isRunning) return;

  //   const checkStatus = async () => {
  //     try {
  //       const runsRes = await fetch(`${API_BASE}/api/discovery/active`);
  //       if (runsRes.ok) {
  //         const runsData = await runsRes.json();
  //         const stillRunning = runsData.length > 0;
  //         
  //         if (!stillRunning) {
  //           console.log('✅ Discovery completed - refreshing data...');
  //           fetchData();
  //         } else {
  //           setActiveRuns(Array.isArray(runsData) ? runsData : []);
  //         }
  //       }
  //     } catch (error) {
  //       console.error('Error checking discovery status:', error);
  //     }
  //   };

  //   const interval = setInterval(checkStatus, 3000); 
  //   return () => clearInterval(interval);
  // }, [isRunning]);

  useEffect(() => {
    let filtered = allYoutubers.filter(yt => yt.has_contact);

    if (searchQuery.trim()) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(yt =>
        yt.channel_title?.toLowerCase().includes(query) ||
        yt.youtube_email?.toLowerCase().includes(query) ||
        yt.scraped_email?.toLowerCase().includes(query) ||
        yt.first_name?.toLowerCase().includes(query) ||
        yt.business_name?.toLowerCase().includes(query)
      );
    }

    setYoutubers(filtered);
  }, [searchQuery, allYoutubers]);

  const startDiscovery = async () => {
    if (!discoveryQuery.trim()) {
      alert('Please enter a search query');
      return;
    }

    try {
      const response = await fetch(`${API_BASE}/api/discovery/start`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: discoveryQuery,
          max_results: maxResults,
          use_expansion: useExpansion,
          campaign_id: selectedCampaign || null
        })
      });

      if (response.ok) {
        const result = await response.json();
        setShowDiscoveryForm(false);
        setIsRunning(true);
        fetchData(); 
      } else {
        alert('Failed to start discovery');
      }
    } catch (error) {
      console.error('Error starting discovery:', error);
      alert('Error starting discovery');
    }
  };

  const pushToInstantly = async () => {
    setIsPushing(true);
    setPushResult(null);
    try {
      const response = await fetch(`${API_BASE}/api/instantly/push`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      });
      const data = await response.json();
      if (response.ok) {
        setPushResult({ success: data.success, message: data.message, pushed: data.pushed });
      } else {
        setPushResult({ success: false, message: data.detail || 'Push failed', pushed: 0 });
      }
    } catch (error) {
      setPushResult({ success: false, message: 'Network error', pushed: 0 });
    } finally {
      setIsPushing(false);
    }
  };

  if (loading) {
    return <div className={styles.loading}>Loading...</div>;
  }

  return (
    <div className={styles.container}>
      <div className={styles.header}>
        <h1>YouTuber Discovery Dashboard</h1>
        <div className={styles.headerButtons}>
          <button 
            className={styles.startDiscoveryBtn} 
            onClick={() => setShowDiscoveryForm(!showDiscoveryForm)}
            disabled={isRunning}
          >
            🚀 {isRunning ? 'Discovery Running...' : 'Start Discovery'}
          </button>
          <button
            className={styles.pushInstantlyBtn}
            onClick={() => { setPushResult(null); setShowPushModal(true); }}
            disabled={isPushing || !stats?.total_contacts}
          >
            ✉️ {isPushing ? 'Pushing...' : 'Push to Instantly'}
          </button>
          <button className={styles.refreshBtn} onClick={() => fetchData()}>
            🔄 Refresh
          </button>
        </div>
      </div>

      {/* Push to Instantly Modal */}
      {showPushModal && (
        <div className={styles.modal}>
          <div className={styles.modalContent}>
            <div className={styles.modalHeader}>
              <h2>✉️ Push Contacts to Instantly</h2>
              <button className={styles.closeBtn} onClick={() => setShowPushModal(false)}>✕</button>
            </div>
            <p style={{color: '#4a5568', marginBottom: '1rem'}}>
              Push <strong>{stats?.total_contacts ?? 0}</strong> contacts from your database directly to your Instantly.ai campaign.
            </p>
            {pushResult && (
              <div style={{
                padding: '0.75rem 1rem',
                borderRadius: '8px',
                marginBottom: '1rem',
                background: pushResult.success ? '#c6f6d5' : '#fed7d7',
                color: pushResult.success ? '#22543d' : '#822727'
              }}>
                {pushResult.success ? '✅' : '❌'} {pushResult.message}
              </div>
            )}
            <div className={styles.formActions}>
              <button className={styles.cancelBtn} onClick={() => setShowPushModal(false)}>
                Close
              </button>
              <button
                className={styles.submitBtn}
                onClick={pushToInstantly}
                disabled={isPushing}
              >
                {isPushing ? '⏳ Pushing...' : '🚀 Push All Contacts'}
              </button>
            </div>
          </div>
        </div>
      )}

      {showDiscoveryForm && (
        <div className={styles.modal}>
          <div className={styles.modalContent}>
            <div className={styles.modalHeader}>
              <h2>Start New Discovery</h2>
              <button className={styles.closeBtn} onClick={() => setShowDiscoveryForm(false)}>✕</button>
            </div>
            <div className={styles.formGroup}>
              <label>Search Query (e.g., "business coach", "fitness trainer")</label>
              <input
                type="text"
                className={styles.formInput}
                value={discoveryQuery}
                onChange={(e) => setDiscoveryQuery(e.target.value)}
                placeholder="Enter niche or industry..."
              />
            </div>
            <div className={styles.formGroup}>
              <label>Maximum Results</label>
              <input
                type="number"
                className={styles.formInput}
                value={maxResults}
                onChange={(e) => setMaxResults(Math.min(parseInt(e.target.value) || 100, 200))}
                min="10"
                max="200"
              />
            </div>
            
            <div className={styles.formGroup}>
              <label className={styles.checkboxLabel}>
                <input
                  type="checkbox"
                  checked={useExpansion}
                  onChange={(e) => setUseExpansion(e.target.checked)}
                  className={styles.checkbox}
                />
                <span>🤖 Use Keyword Expansion (8x more results with AI)</span>
              </label>
              {useExpansion && (
                <p className={styles.helpText}>
                  ✨ AI will generate 8 similar keywords and search each one, then deduplicate results.
                  Expected: 400-600 unique channels instead of 50-100.
                </p>
              )}
            </div>
            
            {campaigns.length > 0 && (
              <div className={styles.formGroup}>
                <label>Instantly.ai Campaign (Optional)</label>
                <select
                  className={styles.formInput}
                  value={selectedCampaign}
                  onChange={(e) => setSelectedCampaign(e.target.value)}
                >
                  <option value="">📊 Export to CSV only</option>
                  {campaigns.map((campaign) => (
                    <option key={campaign.id} value={campaign.id}>
                      🚀 {campaign.name}
                    </option>
                  ))}
                </select>
                {selectedCampaign && (
                  <p className={styles.helpText}>
                    ✉️ Leads will be pushed directly to Instantly.ai and saved as CSV backup
                  </p>
                )}
              </div>
            )}

            <div className={styles.formActions}>
              <button className={styles.cancelBtn} onClick={() => setShowDiscoveryForm(false)}>
                Cancel
              </button>
              <button className={styles.submitBtn} onClick={startDiscovery}>
                🚀 Start Discovery
              </button>
            </div>
          </div>
        </div>
      )}

      {activeRuns.length > 0 && (
        <div className={styles.activeRuns}>
          {activeRuns.map((run) => (
            <div key={run.run_id} className={styles.runCard}>
              <div className={styles.runHeader}>
                <span className={styles.runQuery}>🔍 {run.query}</span>
                <span className={styles.runStatus}>{run.status}</span>
              </div>
              <div className={styles.runMessage}>
                {run.channels_found} channels discovered • {run.contacts_found} contacts found
              </div>
              <div className={styles.runMessage}>{run.message}</div>
            </div>
          ))}
        </div>
      )}

      {stats && (
        <div className={styles.statsGrid}>
          <div className={styles.statCard}>
            <div className={styles.statIcon}>👥</div>
            <div className={styles.statValue}>{stats.total_youtubers}</div>
            <div className={styles.statLabel}>Total Channels</div>
          </div>
          <div className={styles.statCard}>
            <div className={styles.statIcon}>✉️</div>
            <div className={styles.statValue}>{stats.total_contacts}</div>
            <div className={styles.statLabel}>Contacts Found</div>
          </div>
          <div className={styles.statCard}>
            <div className={styles.statIcon}>📊</div>
            <div className={styles.statValue}>{(stats.success_rate || 0).toFixed(1)}%</div>
            <div className={styles.statLabel}>Success Rate</div>
          </div>
        </div>
      )}

      {/* Goals & Progress Tracking */}
      {progress && (
        <div className={styles.progressSection}>
          <h2 className={styles.sectionTitle}>🎯 Goals & Progress</h2>
          
          {/* Daily Progress */}
          <div className={styles.progressCard}>
            <div className={styles.progressHeader}>
              <div>
                <h3 className={styles.progressTitle}>📅 Daily Goal</h3>
                <p className={styles.progressSubtitle}>Target: {progress.daily.goal.toLocaleString()} contacts</p>
              </div>
              <div className={styles.progressStats}>
                <span className={styles.progressActual}>{progress.daily.actual}</span>
                <span className={styles.progressSeparator}>/</span>
                <span className={styles.progressGoal}>{progress.daily.goal}</span>
              </div>
            </div>
            <div className={styles.progressBarContainer}>
              <div 
                className={`${styles.progressBar} ${styles[progress.daily.status]}`}
                style={{width: `${Math.min(progress.daily.percentage, 100)}%`}}
              ></div>
            </div>
            <div className={styles.progressFooter}>
              <span className={styles.progressPercentage}>{progress.daily.percentage}% Complete</span>
              <span className={styles.progressRemaining}>{progress.daily.remaining} remaining</span>
            </div>
          </div>

          {/* Weekly Progress */}
          <div className={styles.progressCard}>
            <div className={styles.progressHeader}>
              <div>
                <h3 className={styles.progressTitle}>📆 Weekly Goal</h3>
                <p className={styles.progressSubtitle}>Target: {progress.weekly.goal.toLocaleString()} contacts</p>
              </div>
              <div className={styles.progressStats}>
                <span className={styles.progressActual}>{progress.weekly.actual}</span>
                <span className={styles.progressSeparator}>/</span>
                <span className={styles.progressGoal}>{progress.weekly.goal}</span>
              </div>
            </div>
            <div className={styles.progressBarContainer}>
              <div 
                className={`${styles.progressBar} ${styles[progress.weekly.status]}`}
                style={{width: `${Math.min(progress.weekly.percentage, 100)}%`}}
              ></div>
            </div>
            <div className={styles.progressFooter}>
              <span className={styles.progressPercentage}>{progress.weekly.percentage}% Complete</span>
              <span className={styles.progressRemaining}>{progress.weekly.remaining} remaining</span>
            </div>
          </div>

          {/* Monthly Progress */}
          <div className={styles.progressCard}>
            <div className={styles.progressHeader}>
              <div>
                <h3 className={styles.progressTitle}>🗓️ Monthly Goal</h3>
                <p className={styles.progressSubtitle}>Target: {progress.monthly.goal.toLocaleString()} contacts</p>
              </div>
              <div className={styles.progressStats}>
                <span className={styles.progressActual}>{progress.monthly.actual}</span>
                <span className={styles.progressSeparator}>/</span>
                <span className={styles.progressGoal}>{progress.monthly.goal}</span>
              </div>
            </div>
            <div className={styles.progressBarContainer}>
              <div 
                className={`${styles.progressBar} ${styles[progress.monthly.status]}`}
                style={{width: `${Math.min(progress.monthly.percentage, 100)}%`}}
              ></div>
            </div>
            <div className={styles.progressFooter}>
              <span className={styles.progressPercentage}>{progress.monthly.percentage}% Complete</span>
              <span className={styles.progressRemaining}>{progress.monthly.remaining} remaining</span>
            </div>
          </div>
        </div>
      )}

      {/* Search Bar */}
      <div className={styles.searchContainer}>
        <input
          type="text"
          placeholder="🔍 Search by channel name, email, or business..."
          className={styles.searchInput}
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
        {searchQuery && (
          <button 
            className={styles.clearBtn} 
            onClick={() => setSearchQuery('')}
          >
            ✕
          </button>
        )}
      </div>

      {/* YouTubers List */}
      <div className={styles.list}>
        {!Array.isArray(youtubers) || youtubers.length === 0 ? (
          <div className={styles.empty}>
            {searchQuery ? 'No channels found matching your search' : 'No channels yet'}
          </div>
        ) : (
          youtubers.map((yt) => {
            const email = yt.youtube_email || yt.scraped_email;
            const firstName = yt.first_name;
            const source = yt.youtube_email ? 'YouTube' : 'Website';

            return (
              <div key={yt.channel_id} className={styles.ytCard}>
                <div className={styles.ytHeader}>
                  <div className={styles.ytInfo}>
                    <a
                      href={yt.channel_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={styles.ytTitle}
                    >
                      {yt.channel_title}
                    </a>
                    <div className={styles.ytMeta}>
                      <span>👥 {(yt.subscribers || 0).toLocaleString()} subscribers</span>
                      {yt.website_url && (
                        <a
                          href={yt.website_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className={styles.website}
                        >
                          🔗 Website
                        </a>
                      )}
                    </div>
                  </div>
                  {email && (
                    <span className={styles.badge}>
                      {source}
                    </span>
                  )}
                </div>

                <div className={styles.contact}>
                  <div className={styles.contactItem}>
                    <strong>Email:</strong>
                    <a href={`mailto:${email}`} className={styles.email}>
                      {email}
                    </a>
                  </div>
                  {firstName && (
                    <div className={styles.contactItem}>
                      <strong>Name:</strong> {firstName}
                    </div>
                  )}
                  {yt.phone && (
                    <div className={styles.contactItem}>
                      <strong>Phone:</strong> {yt.phone}
                    </div>
                  )}
                  {yt.business_name && (
                    <div className={styles.contactItem}>
                      <strong>Business:</strong> {yt.business_name}
                    </div>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
