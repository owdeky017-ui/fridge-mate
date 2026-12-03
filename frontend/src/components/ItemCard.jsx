import React, { useState } from "react";
import { api } from "../api";
import { formatFoodName } from "../foodGlossary";

const NEXT_PORTION = {
  full: "half",
  half: "low",
  low: "full",
};

function formatCountdown(daysLeft) {
  if (daysLeft < 0) {
    return `-${String(Math.abs(daysLeft)).padStart(2, "0")}D`;
  }
  return `${String(daysLeft).padStart(2, "0")}D`;
}

export default function ItemCard({
  item,
  lang,
  t,
  onOpenHalf,
  onFreeze,
  onCyclePortion,
  onConsume,
}) {
  const [menuOpen, setMenuOpen] = useState(false);

  const zoneLabel = {
    fridge: t.zoneFridge,
    freezer: t.zoneFreezer,
    pantry: t.zonePantry,
  }[item.storage_zone];

  const portionLabel = {
    full: t.portionFull,
    half: t.portionHalf,
    low: t.portionLow,
  }[item.portion];

  return (
    <article className="item-row">
      <div className="item-row-main">
        <div className="item-left">
          <div className={`big-countdown urgency-${item.urgency}`}>
            {formatCountdown(item.days_left)}
          </div>

          <div className="item-info">
            <div className="item-title-line">
              <h3 className="item-name">{formatFoodName(item, lang)}</h3>
              <span className="store-stamp">{item.store}</span>
              {item.item_state === "opened" && (
                <span className="store-stamp state-stamp-opened">{portionLabel}</span>
              )}
              {item.item_state === "cooked" && (
                <span className="store-stamp state-stamp-cooked">{t.stateCooked}</span>
              )}
            </div>

            <div className="item-meta">
              <span>
                EXP {item.expiry_date} // {zoneLabel}
                {item.item_state !== "opened" ? ` // ${portionLabel}` : ""}
                {item.opened_date ? ` // ${t.openedOn} ${item.opened_date}` : ""}
              </span>
            </div>

            {item.notes && <p className="item-notes">{item.notes}</p>}
          </div>
        </div>

        <div className="item-primary-controls">
          {item.item_state === "unopened" ? (
            <button
              type="button"
              className="btn-stamp"
              onClick={() => onOpenHalf(item)}
            >
              {t.btnQuickOpen}
            </button>
          ) : (
            <button
              type="button"
              className="btn-stamp btn-stamp-cobalt"
              onClick={() => onConsume(item, "eaten")}
            >
              {t.btnQuickDone}
            </button>
          )}

          <button
            type="button"
            className={`btn-more ${menuOpen ? "is-open" : ""}`}
            onClick={() => setMenuOpen((prev) => !prev)}
            aria-label="More actions"
            aria-expanded={menuOpen}
          >
            ···
          </button>
        </div>
      </div>

      {menuOpen && (
        <div className="item-secondary-tray">
          {item.item_state === "unopened" && (
            <button
              type="button"
              className="btn btn-soft-green"
              onClick={() => onConsume(item, "eaten")}
            >
              {t.btnEaten}
            </button>
          )}

          {item.storage_zone !== "freezer" && (
            <button
              type="button"
              className="btn btn-soft"
              onClick={() => {
                onFreeze(item);
                setMenuOpen(false);
              }}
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
            className="btn btn-soft-red"
            onClick={() => onConsume(item, "discarded")}
          >
            {t.btnDiscard}
          </button>
        </div>
      )}
    </article>
  );
}
