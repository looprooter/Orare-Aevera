# COSMOLOGY Phase 17D — Observatory Platforms

**Status:** Implemented  
**Scope:** UI + View Model grouping only

---

## Platform architecture

```
view_model.observatory = {
  developer: { ... full Phase 17C inspection surface ... },
  astronomy: { sections: { placeholders } },
  astrology: { sections: { placeholders } },
}
```

Platforms are **presentation projections** of the same live View Model. Switching platforms does not recompute or refetch.

---

## React structure

```
Observatory tab
├── PlatformSelector (top-right, CalendarSelectorBox styling)
├── DeveloperPlatform   ← current Observatory (unchanged behavior)
├── AstronomyPlatform   ← Phase 17D shell
└── AstrologyPlatform   ← Phase 17D shell
```

**Default platform:** Developer

---

## Non-goals (deferred)

- Final astronomy/astrology metric curation
- Tooltips, relabeling, section redesign
- Engine / Direct / Derived changes
- Cosmology tab changes
