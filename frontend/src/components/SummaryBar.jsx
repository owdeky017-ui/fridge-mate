import React from "react";

export default function SummaryBar({ items, t }) {
  const counts = items.reduce(
    (acc, item) => {
      acc[item.urgency] = (acc[item.urgency] || 0) + 1;
      return acc;
    },
    { expired: 0, urgent: 0, soon: 0, fresh: 0 }
  );

  return (
    <section className="summary-grid" aria-label="Expiry summary">
      <div className="summary-card urgency-expired">
        <span className="summary-count">{counts.expired}</span>
        <span className="summary-label">{t.expired}</span>
      </div>
      <div className="summary-card urgency-urgent">
        <span className="summary-count">{counts.urgent}</span>
        <span className="summary-label">{t.urgent}</span>
      </div>
      <div className="summary-card urgency-soon">
        <span className="summary-count">{counts.soon}</span>
        <span className="summary-label">{t.soon}</span>
      </div>
      <div className="summary-card urgency-fresh">
        <span className="summary-count">{counts.fresh}</span>
        <span className="summary-label">{t.fresh}</span>
      </div>
    </section>
  );
}
