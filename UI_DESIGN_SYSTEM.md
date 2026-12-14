# Baba Sultan G8 UI design system — TEST ONLY

## Tokens

- Navy `#10223B` anchors navigation and primary actions.
- Royal gold `#D4AF37` marks the brand and selected emphasis.
- Background `#F4F6F9`, white surfaces, ink `#1D2939`, muted text `#667085`.
- Success `#16845B`, warning `#D99A24`, danger `#C74747`; reserve status colors for status and errors.
- System font stack; 4/8/12/16/24 px spacing; 10/14/16 px radii; one light surface shadow.

## POS components

- Fixed brand header, language control, signed-in user, shift and order-type strip.
- Browse pane with search, approved catalog categories, large product targets and text fallback when no approved photo exists.
- Sticky review panel with editable quantities, remove actions, total, payment method and amount, and one main confirm action.
- Separate order-detail and paginated history panels keep manager controls out of the basic item selection flow.
- Inputs and buttons have at least 42 px height and visible keyboard focus. Product names are rendered as text, not HTML.
- At 800 px the cart moves above catalog; at 540 px products use two columns. Reduced-motion preference is honored.

## Language and accessibility

Arabic sets `dir=rtl`; Somali and English set `dir=ltr`. The selected POS language is stored locally in the browser. Catalog names remain exactly as imported from protected V8. Search, category toggles, quantity controls and removal use keyboard-focusable native controls.

## Deliberate limits

No logo or dish photography asset existed in the supplied project, so the interface uses the original text identity and an explicit no-photo placeholder. Category names and server errors inherited from the G7 catalog/API are not fully translated; this gate remains PARTIAL.
