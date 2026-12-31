import "@testing-library/jest-dom";

if (typeof window !== "undefined") {
  window.scrollTo = () => {};
}

if (typeof Element !== "undefined" && !Element.prototype.scrollIntoView) {
  Element.prototype.scrollIntoView = () => {};
}
