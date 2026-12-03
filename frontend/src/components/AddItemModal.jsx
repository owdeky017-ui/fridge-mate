import React, { useRef, useState } from "react";
import { api } from "../api";
import { STORE_OPTIONS } from "../i18n";
import { translateToEnglish } from "../foodGlossary";

function addDaysLocal(days) {
  const d = new Date();
  d.setDate(d.getDate() + days);
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export default function AddItemModal({ presets, lang, t, onClose, onSave, onSaveBulk }) {
  const [entryMode, setEntryMode] = useState("voice"); // "voice" | "single"

  // --- Voice / AI Batch state ---
  const [voiceText, setVoiceText] = useState("");
  const [voiceStore, setVoiceStore] = useState("Aldi");
  const [listening, setListening] = useState(false);
  const [parsing, setParsing] = useState(false);
  const [parseNotice, setParseNotice] = useState("");
  const [parseMode, setParseMode] = useState("");
  const [parseError, setParseError] = useState("");
  const [draftItems, setDraftItems] = useState([]);
  const [savingBulk, setSavingBulk] = useState(false);
  const recognitionRef = useRef(null);

  const supportsWebSpeech =
    typeof window !== "undefined" &&
    Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);

  // --- Single / Preset state ---
  const [presetMode, setPresetMode] = useState("unopened");
  const [activePreset, setActivePreset] = useState(null);

  const [name, setName] = useState("");
  const [nameEn, setNameEn] = useState("");
  const [category, setCategory] = useState("other");
  const [store, setStore] = useState("Aldi");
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
        setVoiceText((prev) => (prev ? `${prev} ${transcript.trim()}` : transcript.trim()));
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

  const handleParseVoice = async () => {
    if (!voiceText.trim() || parsing) return;
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
    }
    setParsing(true);
    setParseError("");
    setParseNotice("");
    try {
      const res = await api.parseItemsText({
        text: voiceText.trim(),
        language: lang,
        default_store: voiceStore,
      });
      setDraftItems(res.items || []);
      setParseNotice(res.notice || "");
      setParseMode(res.mode || "");
      if (!res.items || res.items.length === 0) {
        setParseError(t.voiceEmptyParsed);
      }
    } catch (err) {
      setParseError(err?.message || "Parse failed.");
    } finally {
      setParsing(false);
    }
  };

  const updateDraftItem = (idx, field, value) => {
    setDraftItems((prev) =>
      prev.map((item, i) => (i === idx ? { ...item, [field]: value } : item))
    );
  };

  const removeDraftItem = (idx) => {
    setDraftItems((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleConfirmBulkSave = async () => {
    const valid = draftItems.filter((it) => it.name && it.name.trim());
    if (valid.length === 0 || savingBulk) return;
    setSavingBulk(true);
    setParseError("");
    try {
      await onSaveBulk(valid);
      onClose();
    } catch (err) {
      setParseError(err?.message || "Failed to save items.");
    } finally {
      setSavingBulk(false);
    }
  };

  const applyPreset = (preset, modeOverride = null) => {
    const mode = preset.item_state === "cooked" ? "cooked" : modeOverride || presetMode;
    setActivePreset(preset);
    setName(lang === "zh" ? preset.name_zh : preset.name_en);
    setNameEn(preset.name_en || "");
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
      setStorageZone(preset.key === "sauce_jar" ? "fridge" : preset.default_zone);
      setStore(store === "Homemade" ? "Aldi" : store);
      setPortion("half");
      setExpiryDate(addDaysLocal(preset.opened_days));
    } else {
      setItemState("unopened");
      setStorageZone(preset.default_zone);
      setStore(store === "Homemade" ? "Aldi" : store);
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

  const handleSubmitSingle = async (e) => {
    e.preventDefault();
    if (!name.trim() || submitting) return;
    setSubmitting(true);
    try {
      const trimmedName = name.trim();
      const computedEn = (nameEn || "").trim() || translateToEnglish(trimmedName);
      await onSave({
        name: trimmedName,
        name_en: computedEn === trimmedName ? "" : computedEn,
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
      <div className="modal-sheet modal-sheet-wide" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>{t.addModalTitle}</h2>
          <button type="button" className="icon-close" onClick={onClose} aria-label="Close">
            ×
          </button>
        </div>

        {/* Mode Switcher: Voice/AI Batch vs Single/Presets */}
        <div className="modal-mode-tabs">
          <button
            type="button"
            className={`modal-mode-btn ${entryMode === "voice" ? "active" : ""}`}
            onClick={() => setEntryMode("voice")}
          >
            {t.addTabVoice}
          </button>
          <button
            type="button"
            className={`modal-mode-btn ${entryMode === "single" ? "active" : ""}`}
            onClick={() => setEntryMode("single")}
          >
            {t.addTabSingle}
          </button>
        </div>

        {entryMode === "voice" ? (
          <div className="stack-inner">
            <p className="muted-text" style={{ margin: 0 }}>
              {t.voiceHint}
            </p>

            <textarea
              rows={3}
              className="voice-textarea"
              value={voiceText}
              onChange={(e) => setVoiceText(e.target.value)}
              placeholder={t.voicePlaceholder}
            />

            <div className="voice-toolbar">
              <div className="day-selector">
                <span className="muted-text">{t.voiceDefaultStore}</span>
                <select
                  value={voiceStore}
                  onChange={(e) => setVoiceStore(e.target.value)}
                  className="voice-store-select"
                >
                  {STORE_OPTIONS.filter((s) => s !== "Homemade").map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>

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
                  onClick={handleParseVoice}
                  disabled={parsing || !voiceText.trim()}
                >
                  {parsing ? t.voiceParsingBtn : t.voiceParseBtn}
                </button>
              </div>
            </div>

            {parseError && <div className="error-banner">{parseError}</div>}

            {parseNotice && (
              <div className="notice-row">
                <span className={`mode-pill mode-${parseMode}`}>
                  {parseMode === "ai" ? t.modeAI : t.modeLocal}
                </span>
                <span className="muted-text">{parseNotice}</span>
              </div>
            )}

            {draftItems.length > 0 && (
              <div className="stack-inner">
                <p className="preset-label" style={{ margin: 0 }}>
                  {t.voiceReviewTitle} ({draftItems.length})
                </p>

                <div className="draft-review-list">
                  {draftItems.map((it, idx) => (
                    <div key={idx} className="draft-item-card">
                      <div className="draft-item-top">
                        <input
                          type="text"
                          value={it.name}
                          onChange={(e) => updateDraftItem(idx, "name", e.target.value)}
                        />
                        <button
                          type="button"
                          className="btn-mini"
                          onClick={() => removeDraftItem(idx)}
                          aria-label="Remove item"
                        >
                          ×
                        </button>
                      </div>

                      <div className="draft-item-fields">
                        <select
                          value={it.store}
                          onChange={(e) => updateDraftItem(idx, "store", e.target.value)}
                        >
                          {STORE_OPTIONS.map((s) => (
                            <option key={s} value={s}>
                              {s}
                            </option>
                          ))}
                        </select>

                        <select
                          value={it.item_state}
                          onChange={(e) => updateDraftItem(idx, "item_state", e.target.value)}
                        >
                          <option value="unopened">{t.stateUnopened}</option>
                          <option value="opened">{t.stateOpened}</option>
                          <option value="cooked">{t.stateCooked}</option>
                        </select>

                        <select
                          value={it.storage_zone}
                          onChange={(e) => updateDraftItem(idx, "storage_zone", e.target.value)}
                        >
                          <option value="fridge">{t.zoneFridge}</option>
                          <option value="freezer">{t.zoneFreezer}</option>
                          <option value="pantry">{t.zonePantry}</option>
                        </select>

                        <input
                          type="date"
                          value={it.expiry_date}
                          onChange={(e) => updateDraftItem(idx, "expiry_date", e.target.value)}
                        />
                      </div>

                      {it.notes && (
                        <input
                          type="text"
                          className="draft-note-input"
                          value={it.notes}
                          onChange={(e) => updateDraftItem(idx, "notes", e.target.value)}
                        />
                      )}
                    </div>
                  ))}
                </div>

                <div className="modal-footer">
                  <button type="button" className="btn btn-soft" onClick={onClose}>
                    {t.cancel}
                  </button>
                  <button
                    type="button"
                    className="btn btn-cobalt"
                    onClick={handleConfirmBulkSave}
                    disabled={savingBulk}
                  >
                    {t.voiceConfirmSave(draftItems.length)}
                  </button>
                </div>
              </div>
            )}
          </div>
        ) : (
          <>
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

            <form onSubmit={handleSubmitSingle} className="form-grid">
              <label className="form-field form-span-2">
                <span>{t.fieldName} *</span>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => {
                    setName(e.target.value);
                    setNameEn("");
                  }}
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
          </>
        )}
      </div>
    </div>
  );
}
