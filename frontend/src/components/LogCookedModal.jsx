import React, { useState } from "react";
import { formatFoodName } from "../foodGlossary";

function addDaysLocal(days) {
  const d = new Date();
  d.setDate(d.getDate() + days);
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export default function LogCookedModal({
  presets,
  activeItems,
  initialDishName = "",
  lang,
  t,
  onClose,
  onSubmit,
}) {
  const cookedPresets = presets.filter((p) => p.item_state === "cooked");
  const rawOrOpenedItems = activeItems.filter((item) => item.item_state !== "cooked");

  const [dishName, setDishName] = useState(initialDishName);
  const [category, setCategory] = useState("cooked_meat");
  const [storageZone, setStorageZone] = useState("fridge");
  const [portion, setPortion] = useState("full");
  const [expiryDate, setExpiryDate] = useState(addDaysLocal(3));
  const [fridgeShelfDays, setFridgeShelfDays] = useState(3);
  const [freezerShelfDays, setFreezerShelfDays] = useState(60);
  const [saveAsLeftover, setSaveAsLeftover] = useState(true);
  const [notes, setNotes] = useState("");
  const [tip, setTip] = useState("");
  const [usageMap, setUsageMap] = useState({});
  const [submitting, setSubmitting] = useState(false);

  const applyCookedPreset = (preset) => {
    if (!dishName.trim()) {
      setDishName(lang === "zh" ? preset.name_zh : preset.name_en);
    }
    setCategory(preset.category);
    setFridgeShelfDays(preset.unopened_days);
    setFreezerShelfDays(preset.freezer_days);
    setExpiryDate(addDaysLocal(storageZone === "freezer" ? preset.freezer_days : preset.unopened_days));
    setTip(lang === "zh" ? preset.tip_zh : preset.tip_en);
  };

  const handleZoneChange = (newZone) => {
    setStorageZone(newZone);
    if (newZone === "freezer") {
      setExpiryDate(addDaysLocal(freezerShelfDays));
    } else {
      setExpiryDate(addDaysLocal(fridgeShelfDays));
    }
  };

  const handleUsageChange = (itemId, action) => {
    setUsageMap((prev) => {
      const next = { ...prev };
      if (!action) {
        delete next[itemId];
      } else {
        next[itemId] = action;
      }
      return next;
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!dishName.trim() || submitting) return;
    setSubmitting(true);
    try {
      const ingredientUpdates = Object.entries(usageMap).map(([id, action]) => ({
        item_id: Number(id),
        action,
      }));
      await onSubmit({
        dish_name: dishName.trim(),
        category,
        storage_zone: storageZone,
        portion,
        expiry_date: expiryDate,
        freezer_shelf_days: freezerShelfDays,
        save_as_leftover: saveAsLeftover,
        notes,
        ingredient_updates: ingredientUpdates,
      });
      onClose();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-sheet modal-sheet-wide" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>{t.cookedModalTitle}</h2>
            <p className="modal-subtitle">{t.cookedModalDesc}</p>
          </div>
          <button type="button" className="icon-close" onClick={onClose} aria-label="Close">
            ×
          </button>
        </div>

        <div className="preset-section">
          <p className="preset-label">{t.dishPresets}</p>
          <div className="chip-scroll">
            {cookedPresets.map((p) => (
              <button
                key={p.key}
                type="button"
                className="preset-chip preset-chip-cooked"
                onClick={() => applyCookedPreset(p)}
              >
                {lang === "zh" ? p.name_zh : p.name_en} ({p.unopened_days}d)
              </button>
            ))}
          </div>
          {tip && <div className="tip-banner">{tip}</div>}
        </div>

        <form onSubmit={handleSubmit} className="form-grid">
          <label className="form-field form-span-2">
            <span>{t.dishName} *</span>
            <input
              type="text"
              required
              value={dishName}
              onChange={(e) => setDishName(e.target.value)}
              placeholder={t.dishNamePlaceholder}
            />
          </label>

          <label className="checkbox-row form-span-2">
            <input
              type="checkbox"
              checked={saveAsLeftover}
              onChange={(e) => setSaveAsLeftover(e.target.checked)}
            />
            <span>{t.saveLeftoverToggle}</span>
          </label>

          {saveAsLeftover && (
            <>
              <label className="form-field">
                <span>{t.fieldZone}</span>
                <select value={storageZone} onChange={(e) => handleZoneChange(e.target.value)}>
                  <option value="fridge">{t.zoneFridge}</option>
                  <option value="freezer">{t.zoneFreezer}</option>
                </select>
              </label>

              <label className="form-field">
                <span>{t.fieldExpiry} *</span>
                <input
                  type="date"
                  required
                  value={expiryDate}
                  onChange={(e) => setExpiryDate(e.target.value)}
                />
              </label>

              <label className="form-field">
                <span>{t.fieldPortion}</span>
                <select value={portion} onChange={(e) => setPortion(e.target.value)}>
                  <option value="full">{t.portionFull}</option>
                  <option value="half">{t.portionHalf}</option>
                  <option value="low">{t.portionLow}</option>
                </select>
              </label>

              <div className="quick-days-row form-span-2">
                <span>{t.quickDaysLabel}</span>
                {[1, 2, 3, 4, 30, 60].map((d) => (
                  <button
                    key={d}
                    type="button"
                    className="btn-mini"
                    onClick={() => setExpiryDate(addDaysLocal(d))}
                  >
                    +{d}d
                  </button>
                ))}
              </div>
            </>
          )}

          <label className="form-field form-span-2">
            <span>{t.fieldNotes}</span>
            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder={t.fieldNotesPlaceholder}
            />
          </label>

          <div className="usage-section form-span-2">
            <p className="preset-label">{t.usedIngredientsTitle}</p>
            {rawOrOpenedItems.length === 0 ? (
              <p className="muted-text">{t.noActiveIngredients}</p>
            ) : (
              <div className="usage-list">
                {rawOrOpenedItems.map((item) => {
                  const selected = usageMap[item.id] || "";
                  return (
                    <div key={item.id} className="usage-row">
                      <div className="usage-item-info">
                        <strong>{formatFoodName(item, lang)}</strong>
                        <span className="muted-text">
                          {item.expiry_date} · {item.store}
                        </span>
                      </div>
                      <select
                        value={selected}
                        onChange={(e) => handleUsageChange(item.id, e.target.value)}
                      >
                        <option value="">{t.actionKeep}</option>
                        <option value="finished">{t.actionFinished}</option>
                        <option value="opened_half">{t.actionHalf}</option>
                        <option value="opened_low">{t.actionLow}</option>
                      </select>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          <div className="modal-footer form-span-2">
            <button type="button" className="btn btn-soft" onClick={onClose}>
              {t.cancel}
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {t.saveCooked}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
