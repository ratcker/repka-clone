function CategoryTabs({ categories, activeId, onChange }) {
  return (
    <div className="category-tabs" role="tablist" aria-label="Фильтр по хабам">
      {categories.map((category) => (
        <button
          key={category.id}
          type="button"
          role="tab"
          aria-selected={activeId === category.id}
          className={activeId === category.id ? "category-tab active" : "category-tab"}
          onClick={() => onChange(category.id)}
        >
          {category.name}
        </button>
      ))}
    </div>
  );
}

export default CategoryTabs;
