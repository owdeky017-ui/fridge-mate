import React, { useState } from "react";

export default function HistoryPanel({ history, t, onAddHistory, onDeleteHistory }) {
  const [dishName, setDishName] = useState("");
  const [ingredientsUsed, setIngredientsUsed] = useState("");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!dishName.trim() || submitting) return;
    setSubmitting(true);
    try {
      await onAddHistory({
        dish_name: dishName.trim(),
        ingredients_used: ingredientsUsed.trim(),
        notes: notes.trim(),
        had_leftovers: false,
      });
      setDishName("");
      setIngredientsUsed("");
      setNotes("");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="stack-section">
      <div className="panel-card panel-card-dots riso-dots">
        <h2>{t.historyTitle}</h2>
        <p className="muted-text">{t.historySubtitle}</p>

        <form onSubmit={handleSubmit} className="inline-form-grid">
          <input
            type="text"
            required
            value={dishName}
            onChange={(e) => setDishName(e.target.value)}
            placeholder={t.historyDishPlaceholder}
          />
          <input
            type="text"
            value={ingredientsUsed}
            onChange={(e) => setIngredientsUsed(e.target.value)}
            placeholder={t.historyIngPlaceholder}
          />
          <input
            type="text"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder={t.historyNotePlaceholder}
          />
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {t.historyAddBtn}
          </button>
        </form>
      </div>

      {history.length === 0 ? (
        <div className="empty-box">{t.historyEmpty}</div>
      ) : (
        <div className="item-list" style={{ borderTop: "2px solid var(--ink)" }}>
          {history.map((entry) => (
            <article key={entry.id} className="item-row">
              <div className="item-row-main">
                <div className="item-left">
                  <div
                    className={`big-countdown ${
                      entry.days_ago <= 7 ? "urgency-urgent" : "urgency-fresh"
                    }`}
                  >
                    {String(entry.days_ago).padStart(2, "0")}D
                  </div>
                  <div className="item-info">
                    <div className="item-title-line">
                      <h3 className="item-name">{entry.dish_name}</h3>
                      {entry.days_ago <= 7 && (
                        <span className="store-stamp state-stamp-opened">
                          {t.historyRecentBadge}
                        </span>
                      )}
                      {entry.had_leftovers && (
                        <span className="store-stamp state-stamp-cooked">
                          {t.historyLeftoverBadge}
                        </span>
                      )}
                    </div>
                    <div className="item-meta">
                      <span>
                        {entry.cooked_date} // {t.historyDaysAgo(entry.days_ago)}
                        {entry.ingredients_used ? ` // ${entry.ingredients_used}` : ""}
                      </span>
                    </div>
                    {entry.notes && <p className="item-notes">{entry.notes}</p>}
                  </div>
                </div>
                <button
                  type="button"
                  className="btn btn-soft-red"
                  onClick={() => onDeleteHistory(entry.id)}
                >
                  {t.btnDelete}
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
