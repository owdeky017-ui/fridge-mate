import React, { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { STORE_OPTIONS } from "../i18n";
import { formatFoodName, translateToEnglish } from "../foodGlossary";

const GROCERY_STORES = STORE_OPTIONS.filter((s) => s !== "Homemade");

export default function ShoppingPanel({
  shoppingItems,
  staples = [],
  lang,
  t,
  onRefreshShopping,
  onRefreshStaples,
  onImportedToKitchen,
}) {
  const [days, setDays] = useState(5);
  const [preferredStore, setPreferredStore] = useState("Aldi");
  const [preference, setPreference] = useState("");
  const [listening, setListening] = useState(false);
  const [planning, setPlanning] = useState(false);
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState("");
  const [statusMsg, setStatusMsg] = useState("");
  const [stapleMsg, setStapleMsg] = useState("");
  const [copied, setCopied] = useState(false);
  const recognitionRef = useRef(null);

  const supportsWebSpeech =
    typeof window !== "undefined" &&
    Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop();
        } catch {
          // ignore
        }
      }
    };
  }, []);

  const toggleMic = () => {
    if (!supportsWebSpeech) return;
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }

    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    const rec = new SpeechRec();
    rec.lang = lang === "zh" ? "zh-CN" : "en-IE";
    rec.continuous = true;
    rec.interimResults = false;

    rec.onresult = (event) => {
      let transcript = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        if (event.results[i].isFinal) {
          transcript += event.results[i][0].transcript;
        }
      }
      if (transcript.trim()) {
        setPreference((prev) =>
          prev ? `${prev} ${transcript.trim()}` : transcript.trim()
        );
      }
    };
    rec.onerror = () => {
      setListening(false);
    };
    rec.onend = () => {
      setListening(false);
    };

    recognitionRef.current = rec;
    rec.start();
    setListening(true);
  };

  // Frequent Staples form
  const [stapleName, setStapleName] = useState("");
  const [stapleQty, setStapleQty] = useState("");
  const [stapleStore, setStapleStore] = useState("Aldi");
  const [stapleDays, setStapleDays] = useState(7);

  // Manual shopping item form
  const [manualName, setManualName] = useState("");
  const [manualStore, setManualStore] = useState("Aldi");
  const [manualQty, setManualQty] = useState("");

  const checkedCount = shoppingItems.filter((item) => item.is_checked).length;

  const handlePlan = async () => {
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
    }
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

  const handleAddStaple = async (e) => {
    e.preventDefault();
    if (!stapleName.trim()) return;
    await api.createStaple({
      name: stapleName.trim(),
      name_en: translateToEnglish(stapleName.trim()),
      store: stapleStore,
      quantity_hint: stapleQty.trim(),
      unopened_days: Number(stapleDays) || 7,
      opened_days: Math.min(3, Number(stapleDays) || 3),
    });
    setStapleName("");
    setStapleQty("");
    await onRefreshStaples();
  };

  const handleDeleteStaple = async (id) => {
    await api.deleteStaple(id);
    await onRefreshStaples();
  };

  const handlePushStaples = async (ids = null) => {
    const res = await api.pushStaplesToShopping(ids);
    setStapleMsg(t.staplesPushedMsg(res.added_count, res.skipped_count));
    await onRefreshShopping();
  };

  const handlePinShoppingItemAsStaple = async (item) => {
    await api.createStaple({
      name: item.name,
      name_en: item.name_en || translateToEnglish(item.name),
      category: item.category,
      store: item.store,
      quantity_hint: item.quantity_hint,
      storage_zone: item.storage_zone,
      unopened_days: item.unopened_days,
      opened_days: item.opened_days,
      freezer_days: item.freezer_days,
    });
    await onRefreshStaples();
  };

  const handleManualAdd = async (e) => {
    e.preventDefault();
    if (!manualName.trim()) return;
    await api.addShoppingItem({
      name: manualName.trim(),
      name_en: translateToEnglish(manualName.trim()),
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
      {/* Part 1: Frequent Staples (Quick Rebuy — Aldi / Lidl / Tesco / Dunnes) */}
      <div className="panel-card stack-inner">
        <div className="preset-header-row">
          <div>
            <h2>
              {t.staplesTitle} ({staples.length})
            </h2>
            <p className="muted-text" style={{ margin: "2px 0 0" }}>
              {t.staplesSubtitle}
            </p>
          </div>
          {staples.length > 0 && (
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => handlePushStaples(null)}
            >
              {t.staplesAddAllBtn}
            </button>
          )}
        </div>

        <form onSubmit={handleAddStaple} className="staple-form-grid">
          <input
            type="text"
            required
            value={stapleName}
            onChange={(e) => setStapleName(e.target.value)}
            placeholder={t.staplesNamePlaceholder}
          />
          <input
            type="text"
            value={stapleQty}
            onChange={(e) => setStapleQty(e.target.value)}
            placeholder={t.staplesQtyPlaceholder}
          />
          <select value={stapleStore} onChange={(e) => setStapleStore(e.target.value)}>
            {GROCERY_STORES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <input
            type="number"
            min="1"
            max="365"
            value={stapleDays}
            onChange={(e) => setStapleDays(e.target.value)}
            title={t.staplesDaysPlaceholder}
            aria-label={t.staplesDaysPlaceholder}
          />
          <button type="submit" className="btn btn-cobalt">
            {t.staplesSaveBtn}
          </button>
        </form>

        {stapleMsg && <div className="tip-banner">{stapleMsg}</div>}

        {staples.length === 0 ? (
          <p className="muted-text">{t.staplesEmpty}</p>
        ) : (
          <div className="staple-grid">
            {staples.map((st) => (
              <div key={st.id} className="staple-chip">
                <button
                  type="button"
                  className="staple-chip-add"
                  onClick={() => handlePushStaples([st.id])}
                >
                  <span className="store-stamp">{st.store}</span>
                  <strong>{formatFoodName(st, lang)}</strong>
                  {st.quantity_hint && (
                    <span className="muted-text">· {st.quantity_hint}</span>
                  )}
                  <span className="staple-days">{st.unopened_days}D</span>
                </button>
                <button
                  type="button"
                  className="staple-chip-del"
                  onClick={() => handleDeleteStaple(st.id)}
                  aria-label="Delete staple"
                >
                  ×
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Part 2: Shelf-Life-Paced Grocery Planner */}
      <div className="panel-card panel-card-dots riso-dots">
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

          <div className="day-selector">
            <span className="muted-text">{t.shopStoreLabel}</span>
            {["Aldi", "Lidl", "Tesco", "Dunnes", "Any"].map((st) => (
              <button
                key={st}
                type="button"
                className={`filter-pill ${preferredStore === st ? "active" : ""}`}
                onClick={() => setPreferredStore(st)}
              >
                {st === "Any" ? t.shopStoreAny : st}
              </button>
            ))}
          </div>

          <p className="muted-text" style={{ margin: 0 }}>
            {t.shopVoiceHint}
          </p>

          <textarea
            rows={2}
            className="voice-textarea"
            value={preference}
            onChange={(e) => setPreference(e.target.value)}
            placeholder={t.shopPrefPlaceholder}
          />

          <div className="voice-toolbar">
            <div className="top-actions">
              {supportsWebSpeech && (
                <button
                  type="button"
                  className={`btn ${listening ? "btn-soft-red" : "btn-soft"}`}
                  onClick={toggleMic}
                >
                  {listening ? t.voiceMicStop : t.voiceMicStart}
                </button>
              )}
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
              <strong>{t.shopAlreadyHave}</strong>{" "}
              {plan.already_in_fridge.map((n) => formatFoodName(n, lang)).join(" · ")}
            </div>
          )}

          {plan.avoided_recent_dishes.length > 0 && (
            <div className="avoid-banner riso-dots">
              <div className="avoid-banner-head">NO-REPEAT // {t.avoidedBanner}</div>
              <div className="avoid-tags">
                {plan.avoided_recent_dishes.map((dish, idx) => (
                  <span key={`${dish}-${idx}`} className="avoid-stamp">
                    {dish}
                  </span>
                ))}
              </div>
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
                    <strong>{formatFoodName(item, lang)}</strong>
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

      {/* Part 3: Active Checkable Shopping List */}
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
            {GROCERY_STORES.map((s) => (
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
                    <strong>{formatFoodName(item, lang)}</strong>
                    {item.quantity_hint && (
                      <span className="muted-text"> · {item.quantity_hint}</span>
                    )}
                    {item.reason && <div className="muted-text">{item.reason}</div>}
                  </div>
                </label>
                <div className="badge-row">
                  <span className="store-stamp">{item.store}</span>
                  <button
                    type="button"
                    className="btn-mini"
                    onClick={() => handlePinShoppingItemAsStaple(item)}
                    title={t.staplesPinBtn}
                  >
                    ★ {t.staplesPinBtn}
                  </button>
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
