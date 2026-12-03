import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { DICT } from "./i18n";
import SummaryBar from "./components/SummaryBar";
import ItemCard from "./components/ItemCard";
import AddItemModal from "./components/AddItemModal";
import LogCookedModal from "./components/LogCookedModal";
import RecipePanel from "./components/RecipePanel";
import HistoryPanel from "./components/HistoryPanel";
import ShoppingPanel from "./components/ShoppingPanel";

export default function App() {
  const [lang, setLang] = useState(() => localStorage.getItem("fridgemate_lang") || "en");
  const [activeTab, setActiveTab] = useState("inventory");
  const [zoneFilter, setZoneFilter] = useState("all");
  const [stateFilter, setStateFilter] = useState("all");

  const [items, setItems] = useState([]);
  const [presets, setPresets] = useState([]);
  const [history, setHistory] = useState([]);
  const [shoppingItems, setShoppingItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [hasBackendError, setHasBackendError] = useState(false);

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
    } catch {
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
      // ignore if backend unavailable
    }
  }, []);

  const loadShopping = useCallback(async () => {
    try {
      const data = await api.getShoppingList();
      setShoppingItems(data);
    } catch {
      // ignore if backend unavailable
    }
  }, []);

  useEffect(() => {
    loadItems();
    loadHistory();
    loadShopping();
    api
      .getPresets()
      .then(setPresets)
      .catch(() => {
        setHasBackendError(true);
      });
  }, [loadItems, loadHistory, loadShopping]);

  const filteredItems = items.filter((item) => {
    if (zoneFilter !== "all" && item.storage_zone !== zoneFilter) return false;
    if (stateFilter !== "all" && item.item_state !== stateFilter) return false;
    return true;
  });

  const handleCreateItem = async (payload) => {
    await api.createItem(payload);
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

  return (
    <div className="app-shell">
      <header className="top-bar">
        <div className="top-bar-inner">
          <div className="brand">
            <h1>{t.appName}</h1>
            <p>{t.subtitle}</p>
          </div>
          <div className="top-actions">
            <button
              type="button"
              className="btn btn-soft"
              onClick={() => openCookedModalWithDish("")}
            >
              {t.logCooked}
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => setShowAddModal(true)}
            >
              {t.addFood}
            </button>
            <button type="button" className="btn btn-lang" onClick={toggleLanguage}>
              {t.langToggle}
            </button>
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
            {t.tabInventory} ({items.length})
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === "recipes" ? "active" : ""}`}
            onClick={() => setActiveTab("recipes")}
          >
            {t.tabRecipes}
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === "history" ? "active" : ""}`}
            onClick={() => setActiveTab("history")}
          >
            {t.tabHistory} ({history.length})
          </button>
          <button
            type="button"
            className={`tab-btn ${activeTab === "shopping" ? "active" : ""}`}
            onClick={() => setActiveTab("shopping")}
          >
            {t.tabShopping} ({shoppingItems.length})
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
                  ["unopened", t.stateUnopened],
                  ["opened", t.stateOpened],
                  ["cooked", t.stateCooked],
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
              <section className="item-list">
                {filteredItems.map((item) => (
                  <ItemCard
                    key={item.id}
                    item={item}
                    t={t}
                    onOpenHalf={handleOpenHalf}
                    onFreeze={handleFreeze}
                    onCyclePortion={handleCyclePortion}
                    onConsume={handleConsume}
                  />
                ))}
              </section>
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
            lang={lang}
            t={t}
            onRefreshShopping={loadShopping}
            onImportedToKitchen={handleImportedToKitchen}
          />
        )}

        <footer className="safety-footer">{t.safetyNote}</footer>
      </main>

      {showAddModal && (
        <AddItemModal
          presets={presets}
          lang={lang}
          t={t}
          onClose={() => setShowAddModal(false)}
          onSave={handleCreateItem}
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
