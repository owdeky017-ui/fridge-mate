import React, { useCallback, useEffect, useState } from "react";
import {
  api,
  clearStoredPasscode,
  getStoredPasscode,
  setStoredPasscode,
} from "./api";
import { DICT } from "./i18n";
import SummaryBar from "./components/SummaryBar";
import ItemCard from "./components/ItemCard";
import AddItemModal from "./components/AddItemModal";
import LogCookedModal from "./components/LogCookedModal";
import RecipePanel from "./components/RecipePanel";
import HistoryPanel from "./components/HistoryPanel";
import ShoppingPanel from "./components/ShoppingPanel";
import PricesPanel from "./components/PricesPanel";

export default function App() {
  const [lang, setLang] = useState(() => localStorage.getItem("fridgemate_lang") || "en");
  const [activeTab, setActiveTab] = useState("inventory");
  const [zoneFilter, setZoneFilter] = useState("all");
  const [stateFilter, setStateFilter] = useState("all");

  const [items, setItems] = useState([]);
  const [presets, setPresets] = useState([]);
  const [history, setHistory] = useState([]);
  const [shoppingItems, setShoppingItems] = useState([]);
  const [staples, setStaples] = useState([]);
  const [priceDashboard, setPriceDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [hasBackendError, setHasBackendError] = useState(false);

  const [passcodeRequired, setPasscodeRequired] = useState(false);
  const [locked, setLocked] = useState(false);
  const [passcodeInput, setPasscodeInput] = useState("");
  const [passcodeError, setPasscodeError] = useState(false);

  const [showAddModal, setShowAddModal] = useState(false);
  const [showCookedModal, setShowCookedModal] = useState(false);
  const [prefillDishName, setPrefillDishName] = useState("");

  const t = DICT[lang] || DICT.en;

  const toggleLanguage = () => {
    const next = lang === "en" ? "zh" : "en";
    setLang(next);
    localStorage.setItem("fridgemate_lang", next);
  };

  const loadItems = useCallback(async () => {
    setHasBackendError(false);
    try {
      const fetchedItems = await api.getItems();
      setItems(fetchedItems);
    } catch (err) {
      if (err && err.status === 401) {
        clearStoredPasscode();
        setLocked(true);
        return;
      }
      setHasBackendError(true);
    } finally {
      setLoading(false);
    }
  }, []);

  const loadHistory = useCallback(async () => {
    try {
      const data = await api.getCookingHistory();
      setHistory(data);
    } catch {
      // ignore if backend unavailable or locked
    }
  }, []);

  const loadShopping = useCallback(async () => {
    try {
      const data = await api.getShoppingList();
      setShoppingItems(data);
    } catch {
      // ignore if backend unavailable or locked
    }
  }, []);

  const loadStaples = useCallback(async () => {
    try {
      const data = await api.getStaples();
      setStaples(data);
    } catch {
      // ignore if backend unavailable or locked
    }
  }, []);

  const loadPrices = useCallback(async () => {
    try {
      const data = await api.getPriceDashboard();
      setPriceDashboard(data);
    } catch {
      // ignore if backend unavailable or locked
    }
  }, []);

  const loadAll = useCallback(async () => {
    setLoading(true);
    await Promise.all([
      loadItems(),
      loadHistory(),
      loadShopping(),
      loadStaples(),
      loadPrices(),
      api
        .getPresets()
        .then(setPresets)
        .catch(() => {}),
    ]);
  }, [loadItems, loadHistory, loadShopping, loadStaples, loadPrices]);

  useEffect(() => {
    let active = true;
    async function bootstrap() {
      try {
        const auth = await api.getAuthStatus();
        if (!active) return;
        const required = Boolean(auth?.passcode_required);
        setPasscodeRequired(required);
        if (required && !getStoredPasscode()) {
          setLocked(true);
          setLoading(false);
          return;
        }
      } catch {
        // Proceed to loadAll so backend error banner displays if server is down
      }
      if (active) {
        await loadAll();
      }
    }
    bootstrap();
    return () => {
      active = false;
    };
  }, [loadAll]);

  const handleUnlock = async (e) => {
    e.preventDefault();
    if (!passcodeInput.trim()) return;
    setPasscodeError(false);
    try {
      await api.verifyPasscode(passcodeInput.trim());
      setStoredPasscode(passcodeInput.trim());
      setPasscodeInput("");
      setLocked(false);
      await loadAll();
    } catch {
      setPasscodeError(true);
    }
  };

  const handleManualLock = () => {
    clearStoredPasscode();
    setLocked(true);
  };

  const filteredItems = items.filter((item) => {
    if (zoneFilter !== "all" && item.storage_zone !== zoneFilter) return false;
    if (stateFilter !== "all" && item.item_state !== stateFilter) return false;
    return true;
  });

  const openedItems = filteredItems.filter((i) => i.item_state === "opened");
  const cookedItems = filteredItems.filter((i) => i.item_state === "cooked");
  const sealedItems = filteredItems.filter((i) => i.item_state === "unopened");

  const handleCreateItem = async (payload) => {
    await api.createItem(payload);
    await loadItems();
  };

  const handleCreateItemsBulk = async (itemsList) => {
    await api.createItemsBulk(itemsList);
    await loadItems();
  };

  const handleOpenHalf = async (item) => {
    await api.openItem(item.id, { portion: "half" });
    await loadItems();
  };

  const handleFreeze = async (item) => {
    await api.freezeItem(item.id, {});
    await loadItems();
  };

  const handleCyclePortion = async (item, nextPortion) => {
    await api.updateItem(item.id, { portion: nextPortion });
    await loadItems();
  };

  const handleConsume = async (item, reason) => {
    await api.consumeItem(item.id, reason);
    await loadItems();
  };

  const handleLogCooked = async (payload) => {
    await api.logCookedDish(payload);
    await Promise.all([loadItems(), loadHistory()]);
    setActiveTab(payload.save_as_leftover ? "inventory" : "history");
  };

  const handleAddHistory = async (payload) => {
    await api.addCookingHistory(payload);
    await loadHistory();
  };

  const handleDeleteHistory = async (id) => {
    await api.deleteCookingHistory(id);
    await loadHistory();
  };

  const handleImportedToKitchen = async () => {
    await Promise.all([loadItems(), loadShopping()]);
  };

  const openCookedModalWithDish = (dishName = "") => {
    setPrefillDishName(dishName);
    setShowCookedModal(true);
  };

  const renderSection = (numLabel, accentClass, title, list) => {
    if (list.length === 0) return null;
    return (
      <section key={numLabel}>
        <div className="section-header">
          <div className="section-title-group">
            <span className={`section-num ${accentClass}`}>{numLabel}</span>
            <h2 className="section-heading">{title}</h2>
          </div>
          <span className="section-count">{t.itemsUnit(list.length)}</span>
        </div>
        <div className="item-list">
          {list.map((item) => (
            <ItemCard
              key={item.id}
              item={item}
              lang={lang}
              t={t}
              onOpenHalf={handleOpenHalf}
              onFreeze={handleFreeze}
              onCyclePortion={handleCyclePortion}
              onConsume={handleConsume}
            />
          ))}
        </div>
      </section>
    );
  };

  if (locked) {
    return (
      <div className="app-shell">
        <header className="top-bar">
          <div className="top-bar-inner">
            <div className="brand">
              <div className="brand-eyebrow">{t.mastheadEyebrow}</div>
              <h1>{t.appName}</h1>
            </div>
            <button type="button" className="btn btn-masthead" onClick={toggleLanguage}>
              {t.langToggle}
            </button>
          </div>
        </header>
        <main className="main-content">
          <div className="lock-card panel-card panel-card-dots riso-dots">
            <h2>{t.lockTitle}</h2>
            <p className="muted-text">{t.lockSubtitle}</p>
            <form onSubmit={handleUnlock} className="stack-inner" style={{ marginTop: "14px" }}>
              <input
                type="password"
                autoFocus
                required
                value={passcodeInput}
                onChange={(e) => setPasscodeInput(e.target.value)}
                placeholder={t.lockPlaceholder}
                className="lock-input"
              />
              {passcodeError && <div className="error-banner">{t.lockError}</div>}
              <button type="submit" className="btn btn-primary">
                {t.lockSubmit}
              </button>
            </form>
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="top-bar">
        <div className="top-bar-inner">
          <div className="brand">
            <div className="brand-eyebrow">{t.mastheadEyebrow}</div>
            <h1>{t.appName}</h1>
            <p>{t.subtitle}</p>
          </div>
          <div className="top-actions">
            <button
              type="button"
              className="btn btn-masthead"
              onClick={() => openCookedModalWithDish("")}
            >
              <span className="label-desktop">{t.logCooked}</span>
              <span className="label-mobile">{t.btnShortCooked}</span>
            </button>
            <button
              type="button"
              className="btn btn-masthead-cta"
              onClick={() => setShowAddModal(true)}
            >
              <span className="label-desktop">{t.addFood}</span>
              <span className="label-mobile">{t.btnShortAdd}</span>
            </button>
            <button type="button" className="btn btn-masthead" onClick={toggleLanguage}>
              {t.langToggle}
            </button>
            {passcodeRequired && (
              <button
                type="button"
                className="btn btn-masthead hide-mobile"
                onClick={handleManualLock}
              >
                {t.btnLock}
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="main-content">
        <SummaryBar items={items} t={t} />

        <nav className="main-tabs" aria-label="Primary view">
          <button
            type="button"
            className={`tab-btn ${activeTab === "inventory" ? "active" : ""}`}
            onClick={() => setActiveTab("inventory")}
          >
            01 // {t.tabInventory} ({items.length})
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === "recipes" ? "active" : ""}`}
            onClick={() => setActiveTab("recipes")}
          >
            02 // {t.tabRecipes}
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === "history" ? "active" : ""}`}
            onClick={() => setActiveTab("history")}
          >
            03 // {t.tabHistory} ({history.length})
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === "shopping" ? "active" : ""}`}
            onClick={() => setActiveTab("shopping")}
          >
            04 // {t.tabShopping} ({shoppingItems.length})
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === "prices" ? "active" : ""}`}
            onClick={() => setActiveTab("prices")}
          >
            05 // {t.tabPrices}
          </button>
        </nav>

        {hasBackendError && <div className="error-banner">{t.backendError}</div>}

        {activeTab === "inventory" && (
          <>
            <div className="filter-bar">
              <div className="filter-group">
                {[
                  ["all", t.zoneAll],
                  ["fridge", t.zoneFridge],
                  ["freezer", t.zoneFreezer],
                  ["pantry", t.zonePantry],
                ].map(([value, label]) => (
                  <button
                    key={value}
                    type="button"
                    className={`filter-pill ${zoneFilter === value ? "active" : ""}`}
                    onClick={() => setZoneFilter(value)}
                  >
                    {label}
                  </button>
                ))}
              </div>

              <div className="filter-group">
                {[
                  ["all", t.stateAll],
                  ["opened", t.stateOpened],
                  ["cooked", t.stateCooked],
                  ["unopened", t.stateUnopened],
                ].map(([value, label]) => (
                  <button
                    key={value}
                    type="button"
                    className={`filter-pill ${stateFilter === value ? "active" : ""}`}
                    onClick={() => setStateFilter(value)}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>

            {loading ? (
              <div className="empty-box">{t.loading}</div>
            ) : filteredItems.length === 0 ? (
              <div className="empty-box">
                <h3>{t.emptyTitle}</h3>
                <p>{t.emptyHint}</p>
              </div>
            ) : (
              <div className="inventory-sections">
                {renderSection("01 /", "accent-vermilion", t.secOpenedTitle, openedItems)}
                {renderSection("02 /", "accent-vermilion", t.secCookedTitle, cookedItems)}
                {renderSection("03 /", "accent-cobalt", t.secSealedTitle, sealedItems)}
              </div>
            )}
          </>
        )}

        {activeTab === "recipes" && (
          <RecipePanel
            items={items}
            lang={lang}
            t={t}
            onLogDishFromRecipe={(title) => openCookedModalWithDish(title)}
          />
        )}

        {activeTab === "history" && (
          <HistoryPanel
            history={history}
            t={t}
            onAddHistory={handleAddHistory}
            onDeleteHistory={handleDeleteHistory}
          />
        )}

        {activeTab === "shopping" && (
          <ShoppingPanel
            shoppingItems={shoppingItems}
            staples={staples}
            lang={lang}
            t={t}
            onRefreshShopping={loadShopping}
            onRefreshStaples={loadStaples}
            onImportedToKitchen={handleImportedToKitchen}
          />
        )}

        {activeTab === "prices" && (
          <PricesPanel
            dashboard={priceDashboard}
            lang={lang}
            t={t}
            onRefresh={loadPrices}
          />
        )}

        <footer className="safety-footer">
          <span>{t.safetyNote}</span>
          {passcodeRequired && (
            <button
              type="button"
              className="btn-mini show-mobile-inline"
              onClick={handleManualLock}
              style={{ marginLeft: "8px" }}
            >
              {t.btnLock}
            </button>
          )}
        </footer>
      </main>

      {/* Fixed Bottom Thumb Nav for iPhone / Mobile */}
      <nav className="mobile-bottom-nav" aria-label="Mobile navigation">
        <button
          type="button"
          className={`mobile-nav-item ${activeTab === "inventory" ? "active" : ""}`}
          onClick={() => setActiveTab("inventory")}
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1">
            <rect x="5" y="3" width="14" height="18" />
            <line x1="5" y1="10" x2="19" y2="10" />
            <line x1="8" y1="6.5" x2="8" y2="8" />
            <line x1="8" y1="13" x2="8" y2="16" />
          </svg>
          <span>{t.navShortInventory}</span>
          {items.length > 0 && <em className="mobile-nav-badge">{items.length}</em>}
        </button>

        <button
          type="button"
          className={`mobile-nav-item ${activeTab === "recipes" ? "active" : ""}`}
          onClick={() => setActiveTab("recipes")}
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1">
            <path d="M4 12h16v4a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4v-4Z" />
            <line x1="3" y1="12" x2="21" y2="12" />
            <path d="M9 8V5M12 8V4M15 8V5" />
          </svg>
          <span>{t.navShortRecipes}</span>
        </button>

        <button
          type="button"
          className={`mobile-nav-item ${activeTab === "history" ? "active" : ""}`}
          onClick={() => setActiveTab("history")}
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1">
            <circle cx="12" cy="12" r="8" />
            <polyline points="12 8 12 12 15 14" />
          </svg>
          <span>{t.navShortHistory}</span>
        </button>

        <button
          type="button"
          className={`mobile-nav-item ${activeTab === "shopping" ? "active" : ""}`}
          onClick={() => setActiveTab("shopping")}
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1">
            <path d="M5 6h14l-1.5 11h-11L5 6Z" />
            <path d="M9 6V4a3 3 0 0 1 6 0v2" />
          </svg>
          <span>{t.navShortShopping}</span>
          {shoppingItems.length > 0 && (
            <em className="mobile-nav-badge">{shoppingItems.length}</em>
          )}
        </button>

        <button
          type="button"
          className={`mobile-nav-item ${activeTab === "prices" ? "active" : ""}`}
          onClick={() => setActiveTab("prices")}
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1">
            <path d="M6 3h12v18l-3-2-3 2-3-2-3 2V3Z" />
            <line x1="9" y1="8" x2="15" y2="8" />
            <line x1="9" y1="12" x2="15" y2="12" />
          </svg>
          <span>{t.navShortPrices}</span>
        </button>
      </nav>

      {showAddModal && (
        <AddItemModal
          presets={presets}
          lang={lang}
          t={t}
          onClose={() => setShowAddModal(false)}
          onSave={handleCreateItem}
          onSaveBulk={handleCreateItemsBulk}
        />
      )}

      {showCookedModal && (
        <LogCookedModal
          presets={presets}
          activeItems={items}
          initialDishName={prefillDishName}
          lang={lang}
          t={t}
          onClose={() => setShowCookedModal(false)}
          onSubmit={handleLogCooked}
        />
      )}
    </div>
  );
}
