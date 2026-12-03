import React, { useState } from "react";
import { api } from "../api";
import { STORE_OPTIONS } from "../i18n";

export default function ShoppingPanel({
  shoppingItems,
  lang,
  t,
  onRefreshShopping,
  onImportedToKitchen,
}) {
  const [days, setDays] = useState(5);
  const [preferredStore, setPreferredStore] = useState("Lidl / Tesco / Dunnes");
  const [preference, setPreference] = useState("");
  const [planning, setPlanning] = useState(false);
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState("");
  const [statusMsg, setStatusMsg] = useState("");
  const [copied, setCopied] = useState(false);

  const [manualName, setManualName] = useState("");
  const [manualStore, setManualStore] = useState("Lidl");
  const [manualQty, setManualQty] = useState("");

  const checkedCount = shoppingItems.filter((item) => item.is_checked).length;

  const handlePlan = async () => {
    setPlanning(true);
    setError("");
    setStatusMsg("");
    try {
      const data = await api.planGroceries({
        days,
        language: lang,
        preferred_store: preferredStore,
        preference,
      });
      setPlan(data);
    } catch (err) {
      setError(err.message || "Failed to generate grocery plan.");
    } finally {
      setPlanning(false);
    }
  };

  const handleAddPlanToList = async (replaceExisting) => {
    if (!plan?.recommended_items?.length) return;
    await api.bulkAddShoppingItems(plan.recommended_items, replaceExisting);
    await onRefreshShopping();
  };

  const handleManualAdd = async (e) => {
    e.preventDefault();
    if (!manualName.trim()) return;
    await api.addShoppingItem({
      name: manualName.trim(),
      store: manualStore,
      quantity_hint: manualQty.trim(),
    });
    setManualName("");
    setManualQty("");
    await onRefreshShopping();
  };

  const handleToggleCheck = async (item) => {
    await api.updateShoppingItem(item.id, { is_checked: !item.is_checked });
    await onRefreshShopping();
  };

  const handleDelete = async (id) => {
    await api.deleteShoppingItem(id);
    await onRefreshShopping();
  };

  const handleImportChecked = async () => {
    if (checkedCount === 0) return;
    const res = await api.importCheckedGroceries();
    setStatusMsg(t.shopImportedMsg(res.imported_count));
    await onImportedToKitchen();
  };

  const handleClearChecked = async () => {
    await api.clearShoppingItems(true);
    await onRefreshShopping();
  };

  const handleCopyPrompt = async () => {
    if (!plan?.copy_prompt) return;
    try {
      await navigator.clipboard.writeText(plan.copy_prompt);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      window.prompt("Copy prompt:", plan.copy_prompt);
    }
  };

  return (
    <section className="stack-section">
      {/* Part 1: Grocery Planner */}
      <div className="panel-card">
        <h2>{t.shopTitle}</h2>
        <p className="muted-text">{t.shopSubtitle}</p>

        <div className="planner-controls">
          <div className="day-selector">
            <span className="muted-text">{t.shopDaysLabel}</span>
            {[3, 5, 7].map((d) => (
              <button
                key={d}
                type="button"
                className={`filter-pill ${days === d ? "active" : ""}`}
                onClick={() => setDays(d)}
              >
                {t.shopDaysUnit(d)}
              </button>
            ))}
          </div>

          <div className="recipe-controls">
            <input
              type="text"
              value={preferredStore}
              onChange={(e) => setPreferredStore(e.target.value)}
              aria-label={t.shopStoreLabel}
              style={{ maxWidth: "220px" }}
            />
            <input
              type="text"
              value={preference}
              onChange={(e) => setPreference(e.target.value)}
              placeholder={t.shopPrefPlaceholder}
            />
            <button
              type="button"
              className="btn btn-primary"
              onClick={handlePlan}
              disabled={planning}
            >
              {planning ? t.shopBtnPlanning : t.shopBtnPlan}
            </button>
          </div>
        </div>

        {error && <div className="error-banner">{error}</div>}
      </div>

      {/* Plan Result */}
      {plan && (
        <div className="panel-card stack-inner">
          <div className="notice-row">
            <span className={`mode-pill mode-${plan.mode}`}>
              {plan.mode === "ai" ? t.modeAI : t.modeLocal}
            </span>
            <span className="muted-text">{plan.notice}</span>
            <button type="button" className="btn btn-soft" onClick={handleCopyPrompt}>
              {copied ? t.copied : t.btnCopyPrompt}
            </button>
          </div>

          {plan.already_in_fridge.length > 0 && (
            <div className="tip-banner">
              <strong>{t.shopAlreadyHave}</strong> {plan.already_in_fridge.join(" · ")}
            </div>
          )}

          {plan.avoided_recent_dishes.length > 0 && (
            <div className="tip-banner">
              <strong>{t.avoidedBanner}</strong> {plan.avoided_recent_dishes.join(" · ")}
            </div>
          )}

          <div>
            <p className="preset-label">{t.shopMealOutline}</p>
            <div className="outline-grid">
              {plan.meal_outline.map((m, idx) => (
                <div key={idx} className="outline-card">
                  <span className="badge badge-state-unopened">{m.day_range}</span>
                  <h4>{m.dish}</h4>
                  <p className="muted-text">{m.shelf_note}</p>
                </div>
              ))}
            </div>
          </div>

          <div>
            <div className="preset-header-row">
              <p className="preset-label">{t.shopRecommendedTitle}</p>
              <div className="top-actions">
                <button
                  type="button"
                  className="btn btn-soft"
                  onClick={() => handleAddPlanToList(false)}
                >
                  {t.shopBtnAddAll}
                </button>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => handleAddPlanToList(true)}
                >
                  {t.shopBtnReplaceAll}
                </button>
              </div>
            </div>

            <div className="plan-item-list">
              {plan.recommended_items.map((item, idx) => (
                <div key={`${item.name}-${idx}`} className="plan-item-row">
                  <div>
                    <strong>{item.name}</strong>
                    {item.quantity_hint && (
                      <span className="muted-text"> · {item.quantity_hint}</span>
                    )}
                    {item.reason && <div className="muted-text">{item.reason}</div>}
                  </div>
                  <div className="badge-row">
                    <span className="badge badge-neutral">{item.store}</span>
                    <span className="badge badge-state-unopened">
                      {item.unopened_days}d
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Part 2: Active Checkable Shopping List */}
      <div className="panel-card stack-inner">
        <div className="preset-header-row">
          <h2>
            {t.shopListTitle} ({shoppingItems.length})
          </h2>
          <div className="top-actions">
            {checkedCount > 0 && (
              <>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={handleImportChecked}
                >
                  {t.shopBtnImportChecked(checkedCount)}
                </button>
                <button
                  type="button"
                  className="btn btn-soft"
                  onClick={handleClearChecked}
                >
                  {t.shopBtnClearChecked}
                </button>
              </>
            )}
          </div>
        </div>

        {statusMsg && <div className="tip-banner">{statusMsg}</div>}

        <form onSubmit={handleManualAdd} className="inline-form-grid">
          <input
            type="text"
            value={manualName}
            onChange={(e) => setManualName(e.target.value)}
            placeholder={t.shopManualPlaceholder}
          />
          <input
            type="text"
            value={manualQty}
            onChange={(e) => setManualQty(e.target.value)}
            placeholder={t.shopManualQtyPlaceholder}
          />
          <select value={manualStore} onChange={(e) => setManualStore(e.target.value)}>
            {STORE_OPTIONS.filter((s) => s !== "Homemade").map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <button type="submit" className="btn btn-soft">
            {t.shopBtnAddOne}
          </button>
        </form>

        {shoppingItems.length === 0 ? (
          <p className="muted-text">{t.shopListEmpty}</p>
        ) : (
          <div className="shopping-checklist">
            {shoppingItems.map((item) => (
              <div
                key={item.id}
                className={`shopping-row ${item.is_checked ? "is-checked" : ""}`}
              >
                <label className="shopping-check-label">
                  <input
                    type="checkbox"
                    checked={item.is_checked}
                    onChange={() => handleToggleCheck(item)}
                  />
                  <div>
                    <strong>{item.name}</strong>
                    {item.quantity_hint && (
                      <span className="muted-text"> · {item.quantity_hint}</span>
                    )}
                    {item.reason && <div className="muted-text">{item.reason}</div>}
                  </div>
                </label>
                <div className="badge-row">
                  <span className="badge badge-neutral">{item.store}</span>
                  <button
                    type="button"
                    className="btn-mini"
                    onClick={() => handleDelete(item.id)}
                  >
                    ×
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
