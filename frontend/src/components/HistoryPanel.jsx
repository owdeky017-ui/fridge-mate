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
      <div className="panel-card">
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
        <div className="item-list">
          {history.map((entry) => (
            <article key={entry.id} className="item-card">
              <div className="item-header">
                <div>
                  <h3 className="item-name">{entry.dish_name}</h3>
                  <div className="badge-row">
                    <span className="badge badge-neutral">
                      {entry.cooked_date} · {t.historyDaysAgo(entry.days_ago)}
                    </span>
                    {entry.days_ago <= 7 && (
                      <span className="badge badge-state-opened">{t.historyRecentBadge}</span>
                    )}
                    {entry.had_leftovers && (
                      <span className="badge badge-state-cooked">{t.historyLeftoverBadge}</span>
                    )}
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
              {entry.ingredients_used && (
                <p className="item-meta">
                  <span>{entry.ingredients_used}</span>
                </p>
              )}
              {entry.notes && <p className="item-notes">{entry.notes}</p>}
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
