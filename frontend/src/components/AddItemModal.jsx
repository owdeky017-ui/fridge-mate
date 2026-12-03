import React, { useState } from "react";
import { STORE_OPTIONS } from "../i18n";

function addDaysLocal(days) {
  const d = new Date();
  d.setDate(d.getDate() + days);
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export default function AddItemModal({ presets, lang, t, onClose, onSave }) {
  const [presetMode, setPresetMode] = useState("unopened");
  const [activePreset, setActivePreset] = useState(null);

  const [name, setName] = useState("");
  const [category, setCategory] = useState("other");
  const [store, setStore] = useState("Tesco");
  const [storageZone, setStorageZone] = useState("fridge");
  const [itemState, setItemState] = useState("unopened");
  const [portion, setPortion] = useState("full");
  const [expiryDate, setExpiryDate] = useState(addDaysLocal(6));
  const [openedShelfDays, setOpenedShelfDays] = useState(3);
  const [freezerShelfDays, setFreezerShelfDays] = useState(60);
  const [notes, setNotes] = useState("");
  const [selectedTip, setSelectedTip] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const groceryPresets = presets.filter((p) => p.item_state !== "cooked");
  const cookedPresets = presets.filter((p) => p.item_state === "cooked");

  const applyPreset = (preset, modeOverride = null) => {
    const mode = preset.item_state === "cooked" ? "cooked" : modeOverride || presetMode;
    setActivePreset(preset);
    setName(lang === "zh" ? preset.name_zh : preset.name_en);
    setCategory(preset.category);
    setOpenedShelfDays(preset.opened_days);
    setFreezerShelfDays(preset.freezer_days);
    setSelectedTip(lang === "zh" ? preset.tip_zh : preset.tip_en);

    if (mode === "cooked") {
      setItemState("cooked");
      setStorageZone(preset.default_zone);
      setStore("Homemade");
      setPortion("full");
      setExpiryDate(addDaysLocal(preset.unopened_days));
    } else if (mode === "opened") {
      setItemState("opened");
      // Opened jarred sauces move from pantry to fridge
      setStorageZone(preset.key === "sauce_jar" ? "fridge" : preset.default_zone);
      setStore(store === "Homemade" ? "Tesco" : store);
      setPortion("half");
      setExpiryDate(addDaysLocal(preset.opened_days));
    } else {
      setItemState("unopened");
      setStorageZone(preset.default_zone);
      setStore(store === "Homemade" ? "Tesco" : store);
      setPortion("full");
      setExpiryDate(addDaysLocal(preset.unopened_days));
    }
  };

  const handlePresetModeSwitch = (nextMode) => {
    setPresetMode(nextMode);
    if (activePreset && activePreset.item_state !== "cooked") {
      applyPreset(activePreset, nextMode);
    } else {
      setItemState(nextMode);
      setPortion(nextMode === "opened" ? "half" : "full");
    }
  };

  const handleStateDropdownChange = (nextState) => {
    setItemState(nextState);
    if (nextState === "opened" || nextState === "unopened") {
      setPresetMode(nextState);
      if (activePreset && activePreset.item_state !== "cooked") {
        const targetDays =
          nextState === "opened" ? activePreset.opened_days : activePreset.unopened_days;
        setExpiryDate(addDaysLocal(targetDays));
        setPortion(nextState === "opened" ? "half" : "full");
        if (nextState === "opened" && activePreset.key === "sauce_jar") {
          setStorageZone("fridge");
        }
      }
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!name.trim() || submitting) return;
    setSubmitting(true);
    try {
      await onSave({
        name: name.trim(),
        category,
        store,
        storage_zone: storageZone,
        item_state: itemState,
        portion,
        expiry_date: expiryDate,
        opened_shelf_days: Number(openedShelfDays) || 3,
        freezer_shelf_days: Number(freezerShelfDays) || 60,
        notes,
      });
      onClose();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-sheet" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>{t.addModalTitle}</h2>
          <button type="button" className="icon-close" onClick={onClose} aria-label="Close">
            ×
          </button>
        </div>

        <div className="preset-section">
          <div className="preset-header-row">
            <p className="preset-label">{t.presetIngredients}</p>
            <div className="segmented-toggle" role="group" aria-label="Preset state">
              <button
                type="button"
                className={`seg-btn ${presetMode === "unopened" ? "active" : ""}`}
                onClick={() => handlePresetModeSwitch("unopened")}
              >
                {t.presetModeSealed}
              </button>
              <button
                type="button"
                className={`seg-btn ${presetMode === "opened" ? "active-opened" : ""}`}
                onClick={() => handlePresetModeSwitch("opened")}
              >
                {t.presetModeOpened}
              </button>
            </div>
          </div>

          <div className="chip-scroll">
            {groceryPresets.map((p) => {
              const daysShown = presetMode === "opened" ? p.opened_days : p.unopened_days;
              const tagText =
                presetMode === "opened"
                  ? t.presetOpenedTag(daysShown)
                  : t.presetSealedTag(daysShown);
              return (
                <button
                  key={p.key}
                  type="button"
                  className={`preset-chip ${
                    presetMode === "opened" ? "preset-chip-opened" : ""
                  } ${activePreset?.key === p.key ? "is-chosen" : ""}`}
                  onClick={() => applyPreset(p)}
                >
                  {lang === "zh" ? p.name_zh : p.name_en} · {tagText}
                </button>
              );
            })}
          </div>

          <p className="preset-label">{t.presetCooked}</p>
          <div className="chip-scroll">
            {cookedPresets.map((p) => (
              <button
                key={p.key}
                type="button"
                className={`preset-chip preset-chip-cooked ${
                  activePreset?.key === p.key ? "is-chosen" : ""
                }`}
                onClick={() => applyPreset(p, "cooked")}
              >
                {lang === "zh" ? p.name_zh : p.name_en} · {t.presetFridgeTag(p.unopened_days)}
              </button>
            ))}
          </div>

          {selectedTip && <div className="tip-banner">{selectedTip}</div>}
        </div>

        <form onSubmit={handleSubmit} className="form-grid">
          <label className="form-field form-span-2">
            <span>{t.fieldName} *</span>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={t.fieldNamePlaceholder}
            />
          </label>

          <label className="form-field">
            <span>{t.fieldStore}</span>
            <select value={store} onChange={(e) => setStore(e.target.value)}>
              {STORE_OPTIONS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>

          <label className="form-field">
            <span>{t.fieldZone}</span>
            <select value={storageZone} onChange={(e) => setStorageZone(e.target.value)}>
              <option value="fridge">{t.zoneFridge}</option>
              <option value="freezer">{t.zoneFreezer}</option>
              <option value="pantry">{t.zonePantry}</option>
            </select>
          </label>

          <label className="form-field">
            <span>{t.fieldState}</span>
            <select
              value={itemState}
              onChange={(e) => handleStateDropdownChange(e.target.value)}
            >
              <option value="unopened">{t.stateUnopened}</option>
              <option value="opened">{t.stateOpened}</option>
              <option value="cooked">{t.stateCooked}</option>
            </select>
          </label>

          <label className="form-field">
            <span>{t.fieldPortion}</span>
            <select value={portion} onChange={(e) => setPortion(e.target.value)}>
              <option value="full">{t.portionFull}</option>
              <option value="half">{t.portionHalf}</option>
              <option value="low">{t.portionLow}</option>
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
            <span>{t.fieldOpenedDays}</span>
            <input
              type="number"
              min="1"
              max="365"
              value={openedShelfDays}
              onChange={(e) => setOpenedShelfDays(e.target.value)}
            />
          </label>

          <div className="quick-days-row form-span-2">
            <span>{t.quickDaysLabel}</span>
            {[1, 2, 3, 5, 7, 14, 30].map((d) => (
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

          <label className="form-field form-span-2">
            <span>{t.fieldNotes}</span>
            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder={t.fieldNotesPlaceholder}
            />
          </label>

          <div className="modal-footer form-span-2">
            <button type="button" className="btn btn-soft" onClick={onClose}>
              {t.cancel}
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {t.save}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
