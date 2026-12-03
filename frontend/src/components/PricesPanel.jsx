import React, { useState } from "react";
import { api } from "../api";
import { STORE_OPTIONS } from "../i18n";
import { formatFoodName } from "../foodGlossary";

const GROCERY_STORES = STORE_OPTIONS.filter((s) => s !== "Homemade");

function todayLocalIso() {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

export default function PricesPanel({ dashboard, lang, t, onRefresh }) {
  // Layer 1: 3-second receipt total form
  const [store, setStore] = useState("Aldi");
  const [totalEur, setTotalEur] = useState("");
  const [purchasedDate, setPurchasedDate] = useState(todayLocalIso());
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");

  // Layer 2: optional collapsed key-item price rows
  const [showOptionalItems, setShowOptionalItems] = useState(false);
  const [inlineItems, setInlineItems] = useState([
    { item_name: "", price_eur: "", unit_hint: "" },
  ]);

  // Optional standalone single price entry form
  const [showQuickEntry, setShowQuickEntry] = useState(false);
  const [quickStore, setQuickStore] = useState("Aldi");
  const [quickName, setQuickName] = useState("");
  const [quickPrice, setQuickPrice] = useState("");
  const [quickUnit, setQuickUnit] = useState("");

  const handleInlineChange = (idx, field, value) => {
    setInlineItems((prev) =>
      prev.map((row, i) => (i === idx ? { ...row, [field]: value } : row))
    );
  };

  const addInlineRow = () => {
    setInlineItems((prev) => [...prev, { item_name: "", price_eur: "", unit_hint: "" }]);
  };

  const removeInlineRow = (idx) => {
    setInlineItems((prev) =>
      prev.length <= 1
        ? [{ item_name: "", price_eur: "", unit_hint: "" }]
        : prev.filter((_, i) => i !== idx)
    );
  };

  const handleSaveReceipt = async (e) => {
    e.preventDefault();
    const numericTotal = parseFloat(totalEur);
    if (!numericTotal || numericTotal <= 0 || submitting) return;

    const validInlineItems = showOptionalItems
      ? inlineItems
          .filter((r) => r.item_name.trim() && parseFloat(r.price_eur) > 0)
          .map((r) => ({
            item_name: r.item_name.trim(),
            price_eur: parseFloat(r.price_eur),
            unit_hint: r.unit_hint.trim(),
          }))
      : [];

    setSubmitting(true);
    setFormError("");
    try {
      await api.createReceipt({
        store,
        total_eur: numericTotal,
        purchased_date: purchasedDate,
        notes: notes.trim(),
        items: validInlineItems,
      });
      setTotalEur("");
      setNotes("");
      setInlineItems([{ item_name: "", price_eur: "", unit_hint: "" }]);
      setShowOptionalItems(false);
      await onRefresh();
    } catch (err) {
      setFormError(err?.message || "Failed to save receipt");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteReceipt = async (id) => {
    await api.deleteReceipt(id);
    await onRefresh();
  };

  const handleSaveQuickEntry = async (e) => {
    e.preventDefault();
    const numPrice = parseFloat(quickPrice);
    if (!quickName.trim() || !numPrice || numPrice <= 0) return;
    await api.createPriceEntry({
      store: quickStore,
      item_name: quickName.trim(),
      price_eur: numPrice,
      unit_hint: quickUnit.trim(),
      purchased_date: todayLocalIso(),
    });
    setQuickName("");
    setQuickPrice("");
    setQuickUnit("");
    setShowQuickEntry(false);
    await onRefresh();
  };

  const handleDeleteEntry = async (id) => {
    await api.deletePriceEntry(id);
    await onRefresh();
  };

  const data = dashboard || {
    this_week_eur: 0,
    this_month_eur: 0,
    all_time_eur: 0,
    receipt_count: 0,
    by_store: [],
    receipts: [],
    comparisons: [],
  };

  return (
    <section className="stack-section">
      {/* 3-Column Spending Ledger (fits cleanly on iPhone without horizontal clipping) */}
      <div className="panel-card stack-inner">
        <div className="spend-grid">
          <div className="spend-cell">
            <span className="spend-label">{t.pricesThisWeek}</span>
            <strong className="spend-value is-alert">€{data.this_week_eur.toFixed(2)}</strong>
          </div>
          <div className="spend-cell">
            <span className="spend-label">{t.pricesThisMonth}</span>
            <strong className="spend-value is-cobalt">€{data.this_month_eur.toFixed(2)}</strong>
          </div>
          <div className="spend-cell">
            <span className="spend-label">{t.pricesAllTime}</span>
            <strong className="spend-value">€{data.all_time_eur.toFixed(2)}</strong>
          </div>
        </div>

        {data.by_store.length > 0 && (
          <div className="badge-row" style={{ paddingTop: "8px", borderTop: "1px dashed var(--ink)" }}>
            {data.by_store.map((s) => (
              <span key={s.store} className="store-stamp">
                {s.store} · €{s.total_eur.toFixed(2)}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Layer 1 + Collapsible Layer 2 Form */}
      <div className="panel-card panel-card-dots riso-dots stack-inner">
        <div>
          <h2>{t.pricesTitle}</h2>
          <p className="muted-text" style={{ margin: "2px 0 0" }}>
            {t.pricesSubtitle}
          </p>
        </div>

        <form onSubmit={handleSaveReceipt} className="stack-inner">
          <div className="receipt-form-grid">
            <select
              value={store}
              onChange={(e) => setStore(e.target.value)}
              aria-label={t.pricesStoreLabel}
              className="receipt-store-input"
            >
              {GROCERY_STORES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>

            <input
              type="number"
              inputMode="decimal"
              step="0.01"
              min="0.01"
              required
              value={totalEur}
              onChange={(e) => setTotalEur(e.target.value)}
              placeholder={t.pricesTotalPlaceholder}
              className="receipt-total-input"
            />

            <input
              type="date"
              required
              value={purchasedDate}
              onChange={(e) => setPurchasedDate(e.target.value)}
              className="receipt-date-input"
            />

            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder={t.pricesNotePlaceholder}
              className="receipt-note-input"
            />

            <button type="submit" className="btn btn-primary receipt-submit-btn" disabled={submitting}>
              {t.pricesSaveReceiptBtn}
            </button>
          </div>

          {formError && <div className="error-banner">{formError}</div>}

          {/* Layer 2 Collapsible Drawer */}
          <div>
            <button
              type="button"
              className="btn-collapse-toggle"
              onClick={() => setShowOptionalItems((prev) => !prev)}
            >
              {showOptionalItems ? `▾ ${t.pricesCollapseItems}` : `▸ ${t.pricesExpandItems}`}
            </button>

            {showOptionalItems && (
              <div className="optional-price-drawer">
                {inlineItems.map((row, idx) => (
                  <div key={idx} className="inline-price-row">
                    <input
                      type="text"
                      value={row.item_name}
                      onChange={(e) => handleInlineChange(idx, "item_name", e.target.value)}
                      placeholder={t.pricesItemNamePlaceholder}
                    />
                    <input
                      type="number"
                      step="0.01"
                      min="0.01"
                      value={row.price_eur}
                      onChange={(e) => handleInlineChange(idx, "price_eur", e.target.value)}
                      placeholder={t.pricesItemPricePlaceholder}
                    />
                    <input
                      type="text"
                      value={row.unit_hint}
                      onChange={(e) => handleInlineChange(idx, "unit_hint", e.target.value)}
                      placeholder={t.pricesItemUnitPlaceholder}
                    />
                    <button
                      type="button"
                      className="btn-mini"
                      onClick={() => removeInlineRow(idx)}
                    >
                      ×
                    </button>
                  </div>
                ))}
                <button type="button" className="btn-mini" onClick={addInlineRow}>
                  {t.pricesAddRowBtn}
                </button>
              </div>
            )}
          </div>
        </form>
      </div>

      {/* Section 01: Receipt Log */}
      <section>
        <div className="section-header">
          <div className="section-title-group">
            <span className="section-num accent-vermilion">01 /</span>
            <h2 className="section-heading">{t.pricesReceiptsSection}</h2>
          </div>
          <span className="section-count">{t.itemsUnit(data.receipts.length)}</span>
        </div>

        {data.receipts.length === 0 ? (
          <div className="empty-box" style={{ marginTop: "12px" }}>
            {t.pricesReceiptsEmpty}
          </div>
        ) : (
          <div className="item-list">
            {data.receipts.map((rec) => (
              <article key={rec.id} className="item-row">
                <div className="item-row-main">
                  <div className="item-left">
                    <div className="big-countdown urgency-fresh receipt-amount">
                      €{rec.total_eur.toFixed(2)}
                    </div>
                    <div className="item-info">
                      <div className="item-title-line">
                        <span className="store-stamp">{rec.store}</span>
                        <span className="item-meta" style={{ marginTop: 0 }}>
                          {rec.purchased_date}
                        </span>
                      </div>
                      {rec.notes && <p className="item-notes">{rec.notes}</p>}
                      {rec.items && rec.items.length > 0 && (
                        <div className="badge-row" style={{ marginTop: "6px" }}>
                          {rec.items.map((it) => (
                            <span key={it.id} className="badge badge-neutral">
                              {formatFoodName(it.item_name, lang)}
                              {it.unit_hint ? ` (${it.unit_hint})` : ""} · €
                              {it.price_eur.toFixed(2)}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                  <button
                    type="button"
                    className="btn btn-soft-red"
                    onClick={() => handleDeleteReceipt(rec.id)}
                  >
                    {t.btnDelete}
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {/* Section 02: Key Item Price Comparison */}
      <section>
        <div className="section-header">
          <div className="section-title-group">
            <span className="section-num accent-cobalt">02 /</span>
            <h2 className="section-heading">{t.pricesCompareSection}</h2>
          </div>
          <button
            type="button"
            className="btn-mini"
            onClick={() => setShowQuickEntry((prev) => !prev)}
          >
            {t.pricesQuickEntryBtn}
          </button>
        </div>

        {showQuickEntry && (
          <form onSubmit={handleSaveQuickEntry} className="staple-form-grid" style={{ marginTop: "12px" }}>
            <input
              type="text"
              required
              value={quickName}
              onChange={(e) => setQuickName(e.target.value)}
              placeholder={t.pricesItemNamePlaceholder}
            />
            <input
              type="number"
              step="0.01"
              min="0.01"
              required
              value={quickPrice}
              onChange={(e) => setQuickPrice(e.target.value)}
              placeholder={t.pricesItemPricePlaceholder}
            />
            <select value={quickStore} onChange={(e) => setQuickStore(e.target.value)}>
              {GROCERY_STORES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <input
              type="text"
              value={quickUnit}
              onChange={(e) => setQuickUnit(e.target.value)}
              placeholder={t.pricesItemUnitPlaceholder}
            />
            <button type="submit" className="btn btn-cobalt">
              {t.pricesQuickEntrySave}
            </button>
          </form>
        )}

        {data.comparisons.length === 0 ? (
          <div className="empty-box" style={{ marginTop: "12px" }}>
            {t.pricesCompareEmpty}
          </div>
        ) : (
          <div className="item-list">
            {data.comparisons.map((comp) => (
              <article key={comp.item_name} className="item-row">
                <div className="item-row-main">
                  <div className="item-info">
                    <div className="item-title-line">
                      <h3 className="item-name">{formatFoodName(comp.item_name, lang)}</h3>
                      <span className="store-stamp state-stamp-opened">
                        {t.pricesLowestTag(comp.lowest_price_eur, comp.lowest_store)}
                      </span>
                    </div>
                    <div className="badge-row" style={{ marginTop: "8px" }}>
                      {comp.entries.map((entry) => (
                        <span key={entry.id} className="price-history-pill">
                          <strong>€{entry.price_eur.toFixed(2)}</strong> · {entry.store}
                          {entry.unit_hint ? ` (${entry.unit_hint})` : ""} ·{" "}
                          {entry.purchased_date}
                          <button
                            type="button"
                            className="pill-x"
                            onClick={() => handleDeleteEntry(entry.id)}
                            aria-label="Delete price entry"
                          >
                            ×
                          </button>
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </section>
  );
}
