# SVG Library for Task Cards

This document catalogs reusable SVG snippets for RPG-style task card illustrations. All SVGs are inline (no external dependencies) and use `viewBox` for scalable rendering.

## Color Palette

### RPG Parchment Theme
```
Primary brown:    #8B4513
Light brown:      #A0522D
Dark brown:       #5a2d0c
Parchment:        #fff9ef
Parchment light:  #fffdf7
Gold:             #ffd700
Gold dark:        #ffb000
Border gold:      #c9a96e
Light gold:       #e8d5a3
```

### Level Type Colors
```
Prep (blue):      bg #b8d4e3 / border #5a8fa6
Learn (green):    bg #c8e6c9 / border #4a7a4a
Battle (red):     bg #ffcdd2 / border #c0392b
Review (orange):  bg #ffe0b2 / border #e69500
Loot (purple):    bg #e1bee7 / border #7b3f8a
```

### Maturity Badge Colors
```
L0 (gray):        bg #ECF0F1 / text #BDC3C7
L1 (yellow):      bg #FFF3CD / text #856404
L2 (blue):        bg #D1ECF1 / text #0C5460
L3 (green):       bg #D4EDDA / text #155724
L4 (red):         bg #F8D7DA / text #721C24
```

## Hero Avatar (72x72)

A knight character with helmet, armor, sword, and shield.

```svg
<svg width="72" height="72" viewBox="0 0 72 72">
  <!-- Helmet -->
  <path d="M22 18 Q36 6 50 18 L52 34 L46 34 L46 28 L26 28 L26 34 L20 34 Z" fill="#c0392b" stroke="#5a2d0c" stroke-width="1.5"/>
  <!-- Helmet top plume -->
  <path d="M36 6 L40 0 L32 0 Z" fill="#ffd700" stroke="#5a2d0c" stroke-width="1"/>
  <circle cx="36" cy="3" r="2" fill="#ffd700"/>
  <!-- Face -->
  <rect x="26" y="28" width="20" height="16" fill="#fdebd0" stroke="#5a2d0c" stroke-width="1"/>
  <!-- Eyes -->
  <rect x="30" y="34" width="4" height="3" fill="#2c3e50"/>
  <rect x="38" y="34" width="4" height="3" fill="#2c3e50"/>
  <!-- Mouth -->
  <path d="M32 40 Q36 42 40 40" fill="none" stroke="#5a2d0c" stroke-width="1.2"/>
  <!-- Body armor -->
  <rect x="22" y="44" width="28" height="20" fill="#3498db" stroke="#5a2d0c" stroke-width="1.5" rx="3"/>
  <!-- Armor lines -->
  <line x1="36" y1="44" x2="36" y2="64" stroke="#1a5276" stroke-width="1"/>
  <line x1="22" y1="54" x2="50" y2="54" stroke="#1a5276" stroke-width="1"/>
  <!-- Chest badge -->
  <circle cx="36" cy="54" r="3" fill="#ffd700" stroke="#5a2d0c" stroke-width="1"/>
  <!-- Sword -->
  <line x1="56" y1="20" x2="56" y2="60" stroke="#95a5a6" stroke-width="3"/>
  <line x1="52" y1="20" x2="60" y2="20" stroke="#5a2d0c" stroke-width="2"/>
  <!-- Shield -->
  <path d="M12 48 Q12 42 18 42 L18 58 Q18 62 12 62 Z" fill="#27ae60" stroke="#5a2d0c" stroke-width="1.5"/>
</svg>
```

## Star/Decoration (36x36)

Used in scroll headers as decorative elements.

```svg
<svg width="36" height="36" viewBox="0 0 36 36">
  <path d="M18 2 L22 14 L34 14 L24 22 L28 34 L18 26 L8 34 L12 22 L2 14 L14 14 Z" fill="#ffd700" stroke="#5a2d0c" stroke-width="1.5"/>
</svg>
```

## Monster Card SVGs (64x64)

### Slime (green, easy)
```svg
<svg width="64" height="64" viewBox="0 0 64 64">
  <path d="M12 40 Q12 20 32 20 Q52 20 52 40 L52 50 Q52 54 48 54 L16 54 Q12 54 12 50 Z" fill="#27ae60" stroke="#1a5276" stroke-width="1.5"/>
  <circle cx="24" cy="36" r="3" fill="#fff"/>
  <circle cx="40" cy="36" r="3" fill="#fff"/>
  <circle cx="24" cy="36" r="1.5" fill="#2c3e50"/>
  <circle cx="40" cy="36" r="1.5" fill="#2c3e50"/>
  <path d="M26 44 Q32 48 38 44" fill="none" stroke="#1a5276" stroke-width="1.2"/>
</svg>
```

### Goblin (red, medium)
```svg
<svg width="64" height="64" viewBox="0 0 64 64">
  <path d="M20 20 L32 8 L44 20 L40 28 L24 28 Z" fill="#c0392b" stroke="#5a2d0c" stroke-width="1.5"/>
  <rect x="22" y="28" width="20" height="18" fill="#e74c3c" stroke="#5a2d0c" stroke-width="1"/>
  <path d="M18 28 L22 24 L22 32 Z" fill="#c0392b" stroke="#5a2d0c" stroke-width="1"/>
  <path d="M46 28 L42 24 L42 32 Z" fill="#c0392b" stroke="#5a2d0c" stroke-width="1"/>
  <rect x="26" y="34" width="3" height="3" fill="#ffd700"/>
  <rect x="35" y="34" width="3" height="3" fill="#ffd700"/>
  <path d="M27 42 L32 40 L37 42" fill="none" stroke="#5a2d0c" stroke-width="1.2"/>
</svg>
```

### Dragon (purple, boss)
```svg
<svg width="64" height="64" viewBox="0 0 64 64">
  <path d="M32 8 L40 4 L38 14 L48 10 L44 20 L54 18 L48 28 L56 32 L46 36 L50 46 L40 42 L38 52 L32 46 L26 52 L24 42 L14 46 L18 36 L8 32 L16 28 L10 18 L20 20 L16 10 L26 14 L24 4 Z" fill="#8e44ad" stroke="#4a235a" stroke-width="1.5"/>
  <circle cx="28" cy="28" r="3" fill="#ffd700"/>
  <circle cx="36" cy="28" r="3" fill="#ffd700"/>
  <circle cx="28" cy="28" r="1.5" fill="#c0392b"/>
  <circle cx="36" cy="28" r="1.5" fill="#c0392b"/>
  <path d="M28 38 Q32 42 36 38" fill="none" stroke="#4a235a" stroke-width="1.5"/>
  <path d="M30 40 L30 44 M34 40 L34 44" stroke="#fff" stroke-width="1"/>
</svg>
```

### Number Monster (themed for math)
```svg
<svg width="64" height="64" viewBox="0 0 64 64">
  <circle cx="32" cy="32" r="24" fill="#e74c3c" stroke="#5a2d0c" stroke-width="2"/>
  <text x="32" y="40" text-anchor="middle" fill="#fff" font-size="24" font-weight="bold" font-family="Arial">?</text>
  <circle cx="24" cy="26" r="3" fill="#fff"/>
  <circle cx="40" cy="26" r="3" fill="#fff"/>
  <circle cx="24" cy="26" r="1.5" fill="#2c3e50"/>
  <circle cx="40" cy="26" r="1.5" fill="#2c3e50"/>
</svg>
```

## Equipment Icons (40x40)

### Practice Book (战斗记录)
```svg
<svg width="40" height="40" viewBox="0 0 40 40">
  <path d="M20 4 L23 14 L33 14 L25 20 L28 30 L20 24 L12 30 L15 20 L7 14 L17 14 Z" fill="#f1c40f" stroke="#5a2d0c" stroke-width="1"/>
</svg>
```

### Pencil (武器)
```svg
<svg width="40" height="40" viewBox="0 0 40 40">
  <line x1="20" y1="6" x2="20" y2="32" stroke="#95a5a6" stroke-width="3"/>
  <path d="M14 32 L26 32 L26 36 L14 36 Z" fill="#5a2d0c"/>
  <line x1="14" y1="8" x2="26" y2="8" stroke="#5a2d0c" stroke-width="2"/>
</svg>
```

### Error Notebook (复仇笔记)
```svg
<svg width="40" height="40" viewBox="0 0 40 40">
  <path d="M10 8 L30 8 L30 30 Q30 34 20 34 Q10 34 10 30 Z" fill="#e74c3c" stroke="#5a2d0c" stroke-width="1.5"/>
  <line x1="20" y1="8" x2="20" y2="34" stroke="#fff" stroke-width="1"/>
  <text x="14" y="22" fill="#fff" font-size="8">错</text>
  <text x="22" y="22" fill="#fff" font-size="8">题</text>
</svg>
```

## Skill Badge (28x28)

Numbered skill point indicator.

```svg
<svg width="28" height="28" viewBox="0 0 28 28">
  <circle cx="14" cy="14" r="11" fill="#3498db" stroke="#1a5276" stroke-width="1.5"/>
  <text x="14" y="18" text-anchor="middle" fill="#fff" font-size="12" font-weight="bold">1</text>
</svg>
```

## Treasure Chest (40x40)

Used in the "Loot" section of task cards.

```svg
<svg width="40" height="40" viewBox="0 0 40 40">
  <rect x="8" y="18" width="24" height="16" fill="#8B4513" stroke="#5a2d0c" stroke-width="1.5" rx="2"/>
  <path d="M8 18 Q8 10 20 10 Q32 10 32 18" fill="#A0522D" stroke="#5a2d0c" stroke-width="1.5"/>
  <rect x="18" y="22" width="4" height="8" fill="#ffd700" stroke="#5a2d0c" stroke-width="1"/>
  <circle cx="20" cy="24" r="1.5" fill="#5a2d0c"/>
</svg>
```

## Book Icon (22x22)

Used in level headers for "Learn" section.

```svg
<svg width="22" height="22" viewBox="0 0 22 22">
  <path d="M4 4 Q4 3 5 3 L10 3 Q11 3 11 4 L11 18 Q11 17 10 17 L5 17 Q4 17 4 18 Z" fill="#27ae60" stroke="#5a2d0c" stroke-width="1"/>
  <path d="M11 4 Q11 3 12 3 L17 3 Q18 3 18 4 L18 18 Q18 17 17 17 L12 17 Q11 17 11 18 Z" fill="#2ecc71" stroke="#5a2d0c" stroke-width="1"/>
  <line x1="6" y1="7" x2="9" y2="7" stroke="#fff" stroke-width="0.5"/>
  <line x1="6" y1="9" x2="9" y2="9" stroke="#fff" stroke-width="0.5"/>
  <line x1="13" y1="7" x2="16" y2="7" stroke="#fff" stroke-width="0.5"/>
  <line x1="13" y1="9" x2="16" y2="9" stroke="#fff" stroke-width="0.5"/>
</svg>
```

## Backpack/Prep Icon (22x22)

Used in level headers for "Prep" section.

```svg
<svg width="22" height="22" viewBox="0 0 22 22">
  <rect x="4" y="8" width="14" height="10" fill="#f39c12" stroke="#5a2d0c" stroke-width="1" rx="2"/>
  <rect x="7" y="10" width="8" height="6" fill="#fff"/>
  <path d="M8 4 L14 4 L14 8 L8 8 Z" fill="#c0392b" stroke="#5a2d0c" stroke-width="1"/>
  <circle cx="11" cy="13" r="1.5" fill="#c0392b"/>
</svg>
```

## EXP Progress Bar

```html
<div class="exp-bar-container">
  <div class="exp-bar">
    <div class="exp-fill" style="width: {percentage}%;">
      <span>{current_exp}/{next_level_exp}</span>
    </div>
  </div>
  <div class="exp-labels">
    <span>Lv{current_level} {current_title}</span>
    <span>Lv{next_level} {next_title}</span>
  </div>
</div>
```

CSS:
```css
.exp-bar-container {
  background: #fff;
  border: 2px solid #8B4513;
  border-radius: 8px;
  padding: 8px 12px;
  margin: 6px 0;
}
.exp-bar {
  height: 22px;
  background: #e8e0d0;
  border-radius: 11px;
  overflow: hidden;
  position: relative;
  border: 1px solid #8B4513;
}
.exp-fill {
  height: 100%;
  background: linear-gradient(90deg, #ffd700, #ffb000, #ff8c00);
  border-radius: 11px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  padding-right: 6px;
  font-size: 10px;
  color: #5a2d0c;
  font-weight: bold;
}
```

## Custom SVG Creation Guide

When creating new SVG illustrations for task cards:

1. **Keep viewBox consistent**: Use 64x64 for monsters, 40x40 for equipment, 22x22 for level icons, 28x28 for skill badges
2. **Use the color palette** defined above for visual consistency
3. **Stroke width**: 1.5px for main outlines, 1px for details, 0.5px for fine lines
4. **Fill colors**: Solid fills with stroke outlines; avoid gradients in small SVGs
5. **Character expressions**: Eyes + mouth are enough to convey emotion. Use simple geometric shapes.
6. **Subject theming**: For math monsters, include numbers/symbols; for English monsters, include letters; for Chinese, include characters.
7. **Accessibility**: Add `aria-label` attributes for screen readers if the SVG conveys important information.
