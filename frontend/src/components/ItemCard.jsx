import React from "react";
import { api } from "../api";

const NEXT_PORTION = {
  full: "half",
  half: "low",
  low: "full",
};

export default function ItemCard({
  item,
  t,
  onOpenHalf,
  onFreeze,
  onCyclePortion,
  onConsume,
}) {
  const zoneLabel = {
    fridge: t.zoneFridge,
    freezer: t.zoneFreezer,
    pantry: t.zonePantry,
  }[item.storage_zone];

  const stateLabel = {
    unopened: t.stateUnopened,
    opened: t.stateOpened,
    cooked: t.stateCooked,
  }[item.item_state];

  const portionLabel = {
    full: t.portionFull,
    half: t.portionHalf,
    low: t.portionLow,
  }[item.portion];

  let countdownText = t.daysLeft(item.days_left);
  if (item.days_left < 0) {
    countdownText = t.daysOverdue(item.days_left);
  } else if (item.days_left === 0) {
    countdownText = t.dueToday;
  }

  return (
    <article className={`item-card urgency-border-${item.urgency}`}>
      <div className="item-header">
        <div className="item-title-block">
          <h3 className="item-name">{item.name}</h3>
          <div className="badge-row">
            <span className={`badge badge-state-${item.item_state}`}>{stateLabel}</span>
            <span className="badge badge-neutral">{zoneLabel}</span>
            <span className="badge badge-neutral">{item.store}</span>
            <span className="badge badge-portion">{portionLabel}</span>
          </div>
        </div>
        <div className={`countdown-pill urgency-pill-${item.urgency}`}>
          {countdownText}
        </div>
      </div>

      <div className="item-meta">
        <span>
          {t.expiresOn}: <strong>{item.expiry_date}</strong>
        </span>
        {item.opened_date && (
          <span>
            {t.openedOn}: {item.opened_date}
          </span>
        )}
      </div>

      {item.notes && <p className="item-notes">{item.notes}</p>}

      <div className="item-actions">
        {item.item_state === "unopened" && (
          <button
            type="button"
            className="btn btn-soft-amber"
            onClick={() => onOpenHalf(item)}
          >
            {t.btnOpenHalf}
          </button>
        )}

        {item.storage_zone !== "freezer" && (
          <button
            type="button"
            className="btn btn-soft-blue"
            onClick={() => onFreeze(item)}
          >
            {t.btnFreeze}
          </button>
        )}

        <button
          type="button"
          className="btn btn-soft"
          onClick={() => onCyclePortion(item, NEXT_PORTION[item.portion] || "half")}
        >
          {t.btnCyclePortion}: {portionLabel}
        </button>

        <a
          className="btn btn-soft"
          href={api.getIcsUrl(item.id)}
          download={`fridgemate-${item.id}.ics`}
        >
          {t.btnCalendar}
        </a>

        <button
          type="button"
          className="btn btn-soft-green"
          onClick={() => onConsume(item, "eaten")}
        >
          {t.btnEaten}
        </button>

        <button
          type="button"
          className="btn btn-soft-red"
          onClick={() => onConsume(item, "discarded")}
        >
          {t.btnDiscard}
        </button>
      </div>
    </article>
  );
}
