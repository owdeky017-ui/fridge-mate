import React, { useState } from "react";
import { api } from "../api";

export default function RecipePanel({ items, lang, t, onLogDishFromRecipe }) {
  const [selectedIds, setSelectedIds] = useState([]);
  const [preference, setPreference] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  const toggleItem = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((itemId) => itemId !== id) : [...prev, id]
    );
  };

  const handleGenerate = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.suggestRecipes({
        item_ids: selectedIds,
        language: lang,
        preference,
      });
      setResult(data);
    } catch (err) {
      setError(err.message || "Failed to generate recipes.");
    } finally {
      setLoading(false);
    }
  };

  const handleCopyPrompt = async () => {
    if (!result?.copy_prompt) return;
    try {
      await navigator.clipboard.writeText(result.copy_prompt);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Fallback if clipboard API is unavailable on non-HTTPS LAN context
      window.prompt("Copy prompt:", result.copy_prompt);
    }
  };

  if (items.length === 0) {
    return (
      <section className="empty-box">
        <h3>{t.recipesTitle}</h3>
        <p>{t.noItemsForRecipe}</p>
      </section>
    );
  }

  return (
    <section className="stack-section">
      <div className="panel-card panel-card-dots riso-dots">
        <h2>{t.recipesTitle}</h2>
        <p className="muted-text">{t.recipesSubtitle}</p>

        <div className="selectable-grid">
          {items.map((item) => {
            const active = selectedIds.includes(item.id);
            return (
              <button
                key={item.id}
                type="button"
                className={`select-chip urgency-chip-${item.urgency} ${active ? "is-selected" : ""}`}
                onClick={() => toggleItem(item.id)}
              >
                <span>{item.name}</span>
                <small>
                  {item.days_left < 0
                    ? t.daysOverdue(item.days_left)
                    : item.days_left === 0
                    ? t.dueToday
                    : t.daysLeft(item.days_left)}
                </small>
              </button>
            );
          })}
        </div>

        <div className="recipe-controls">
          <input
            type="text"
            value={preference}
            onChange={(e) => setPreference(e.target.value)}
            placeholder={t.prefPlaceholder}
            aria-label={t.prefLabel}
          />
          <button
            type="button"
            className="btn btn-primary"
            onClick={handleGenerate}
            disabled={loading}
          >
            {loading ? t.btnGenerating : t.btnGenerate}
          </button>
        </div>

        {error && <div className="error-banner">{error}</div>}
      </div>

      {result && (
        <div className="stack-inner">
          {result.avoided_recent_dishes && result.avoided_recent_dishes.length > 0 && (
            <div className="avoid-banner riso-dots">
              <div className="avoid-banner-head">NO-REPEAT // {t.avoidedBanner}</div>
              <div className="avoid-tags">
                {result.avoided_recent_dishes.map((dish, idx) => (
                  <span key={`${dish}-${idx}`} className="avoid-stamp">
                    {dish}
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="notice-row">
            <span className={`mode-pill mode-${result.mode}`}>
              {result.mode === "ai" ? t.modeAI : t.modeLocal}
            </span>
            <span className="muted-text">{result.notice}</span>
            <button type="button" className="btn btn-soft" onClick={handleCopyPrompt}>
              {copied ? t.copied : t.btnCopyPrompt}
            </button>
          </div>

          <div className="recipe-grid">
            {result.recipes.map((recipe, idx) => (
              <article key={`${recipe.title}-${idx}`} className="recipe-card">
                <div className="recipe-card-head">
                  <h3>{recipe.title}</h3>
                  <span className="time-pill">{t.minutes(recipe.time_minutes)}</span>
                </div>

                {recipe.used_ingredients.length > 0 && (
                  <p className="recipe-line">
                    <strong>{t.usesLabel}</strong> {recipe.used_ingredients.join(", ")}
                  </p>
                )}

                {recipe.extra_ingredients.length > 0 && (
                  <p className="recipe-line muted-text">
                    <strong>{t.extraLabel}</strong> {recipe.extra_ingredients.join(", ")}
                  </p>
                )}

                <ol className="recipe-steps">
                  {recipe.steps.map((step, sIdx) => (
                    <li key={sIdx}>{step}</li>
                  ))}
                </ol>

                {recipe.leftover_tip && (
                  <div className="tip-banner">
                    <strong>{t.leftoverLabel}</strong> {recipe.leftover_tip}
                  </div>
                )}

                <button
                  type="button"
                  className="btn btn-cobalt recipe-log-btn"
                  onClick={() => onLogDishFromRecipe(recipe.title)}
                >
                  {t.btnLogThisDish}
                </button>
              </article>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
