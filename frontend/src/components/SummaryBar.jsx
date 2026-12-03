import React from "react";

export default function SummaryBar({ items, t }) {
  const expiredCount = items.filter((i) => i.urgency === "expired").length;
  const urgentCount = items.filter((i) => i.urgency === "urgent").length;
  const openedCount = items.filter((i) => i.item_state === "opened").length;
  const cookedCount = items.filter((i) => i.item_state === "cooked").length;
  const sealedCount = items.filter((i) => i.item_state === "unopened").length;

  const pad = (n) => String(n).padStart(2, "0");

  return (
    <section className="press-ticker" aria-label="Kitchen status summary">
      <div className="ticker-metrics">
        <span className={`ticker-stat ${expiredCount + urgentCount > 0 ? "is-alert" : ""}`}>
          <span className="ticker-num">{pad(expiredCount + urgentCount)}</span>
          <span className="ticker-label">{t.urgent}</span>
        </span>
        <span className="ticker-sep">//</span>
        <span className="ticker-stat">
          <span className="ticker-num">{pad(openedCount)}</span>
          <span className="ticker-label">{t.stateOpened}</span>
        </span>
        <span className="ticker-sep">//</span>
        <span className="ticker-stat">
          <span className="ticker-num">{pad(cookedCount)}</span>
          <span className="ticker-label">{t.stateCooked}</span>
        </span>
        <span className="ticker-sep">//</span>
        <span className="ticker-stat is-cobalt">
          <span className="ticker-num">{pad(sealedCount)}</span>
          <span className="ticker-label">{t.stateUnopened}</span>
        </span>
      </div>

      <div className="ticker-stat">
        <span className="ticker-num">{pad(items.length)}</span>
        <span className="ticker-label">{t.fresh}</span>
      </div>
    </section>
  );
}
