import React, { useState } from "react";
import { api } from "../api";
import { formatFoodName } from "../foodGlossary";

export default function RecipePanel({ items, lang, t, onLogDishFromRecipe }) {
  const [selectedIds, setSelectedIds] = useState([]);
  const [includeFreezer, setIncludeFreezer] = useState(false);
  const [preference, setPreference] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [expandedIdx, setExpandedIdx] = useState({ 0: true });
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  const visibleItems = includeFreezer
    ? items
    : items.filter((item) => item.storage_zone !== "freezer");

  const handleToggleIncludeFreezer = (checked) => {
    setIncludeFreezer(checked);
    if (!checked) {
      const freezerIds = new Set(
        items.filter((i) => i.storage_zone === "freezer").map((i) => i.id)
      );
      setSelectedIds((prev) => prev.filter((id) => !freezerIds.has(id)));
    }
  };

  const toggleItem = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((itemId) => itemId !== id) : [...prev, id]
    );
  };

  const toggleRecipeExpand = (idx) => {
    setExpandedIdx((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  const handleDismissRecipe = (idx) => {
    setResult((prev) => {
      if (!prev) return null;
      const remaining = prev.recipes.filter((_, i) => i !== idx);
      if (remaining.length === 0) return null;
      return { ...prev, recipes: remaining };
    });
    setExpandedIdx({ 0: true });
  };

  const handleClearResults = () => {
    setResult(null);
    setExpandedIdx({ 0: true });
  };

  const handleGenerate = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.suggestRecipes({
        item_ids: selectedIds,
        language: lang,
        preference,
        include_freezer: includeFreezer,
      });
      setResult(data);
      // Auto-expand the first recipe so detailed steps are immediately readable
      setExpandedIdx({ 0: true });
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

        <label className="checkbox-row" style={{ marginTop: "10px" }}>
          <input
            type="checkbox"
            checked={includeFreezer}
            onChange={(e) => handleToggleIncludeFreezer(e.target.checked)}
          />
          <span>{t.includeFreezerToggle}</span>
        </label>

        <div className="selectable-grid">
          {visibleItems.map((item) => {
            const active = selectedIds.includes(item.id);
            return (
              <button
                key={item.id}
                type="button"
                className={`select-chip urgency-chip-${item.urgency} ${active ? "is-selected" : ""}`}
                onClick={() => toggleItem(item.id)}
              >
                <span>{formatFoodName(item, lang)}</span>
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
            <button type="button" className="btn btn-soft-red" onClick={handleClearResults}>
              {t.btnClearRecipes}
            </button>
          </div>

          <div className="recipe-stack">
            {result.recipes.map((recipe, idx) => {
              const isOpen = Boolean(expandedIdx[idx]);
              return (
                <article key={`${recipe.title}-${idx}`} className="recipe-card">
                  <div className="recipe-card-head">
                    <h3>
                      {String(idx + 1).padStart(2, "0")} / {recipe.title}
                    </h3>
                    <div className="badge-row">
                      <span className="time-pill">{t.minutes(recipe.time_minutes)}</span>
                      <button
                        type="button"
                        className="btn-mini"
                        onClick={() => handleDismissRecipe(idx)}
                        title={t.btnDismissRecipe}
                        aria-label={t.btnDismissRecipe}
                      >
                        ×
                      </button>
                    </div>
                  </div>

                  {recipe.used_ingredients.length > 0 && (
                    <p className="recipe-line">
                      <strong>{t.usesLabel}</strong> {recipe.used_ingredients.join(" · ")}
                    </p>
                  )}

                  {recipe.extra_ingredients.length > 0 && (
                    <p className="recipe-line muted-text">
                      <strong>{t.extraLabel}</strong> {recipe.extra_ingredients.join(" · ")}
                    </p>
                  )}

                  <button
                    type="button"
                    className="btn-collapse-toggle"
                    style={{ marginTop: "10px" }}
                    onClick={() => toggleRecipeExpand(idx)}
                  >
                    {isOpen ? `▾ ${t.btnHideSteps}` : `▸ ${t.btnShowSteps}`}
                  </button>

                  {isOpen && (
                    <div className="recipe-stages">
                      {recipe.prep_steps && recipe.prep_steps.length > 0 && (
                        <div className="recipe-stage">
                          <div className="stage-title">{t.stagePrep}</div>
                          <ol className="recipe-steps">
                            {recipe.prep_steps.map((s, sIdx) => (
                              <li key={sIdx}>{s}</li>
                            ))}
                          </ol>
                        </div>
                      )}

                      {recipe.marinade_steps && recipe.marinade_steps.length > 0 && (
                        <div className="recipe-stage stage-marinade">
                          <div className="stage-title">{t.stageMarinade}</div>
                          <ol className="recipe-steps">
                            {recipe.marinade_steps.map((s, sIdx) => (
                              <li key={sIdx}>{s}</li>
                            ))}
                          </ol>
                        </div>
                      )}

                      {recipe.steps && recipe.steps.length > 0 && (
                        <div className="recipe-stage stage-cook">
                          <div className="stage-title">{t.stageCook}</div>
                          <ol className="recipe-steps">
                            {recipe.steps.map((s, sIdx) => (
                              <li key={sIdx}>{s}</li>
                            ))}
                          </ol>
                        </div>
                      )}
                    </div>
                  )}

                  {recipe.leftover_tip && (
                    <div className="tip-banner" style={{ marginBottom: "12px" }}>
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
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
