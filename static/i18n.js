/** Texts of the app. Labels of cities, categories and features are in data/catalog.json. */
const TEXTS = {
  de: {
    title: "Laborsuche",
    subtitle: "DEXA Body Composition und Blutwerte für Selbstzahler",
    language: "Sprache", city: "Stadt", category: "Kategorie", filter: "Filter", results: "Ergebnisse", provider: "Anbieter", map: "Karte",
    resize: "Breite der Leiste ändern",
    toDark: "Dunkles Design einschalten", toLight: "Helles Design einschalten",
    all: "Alle",
    showUnconfirmed: "Auch unbestätigte Anbieter",
    chooseCategory: "Wähle DEXA oder Blutlabor, um nach einzelnen Leistungen zu filtern.",
    moreFilters: "Nach Leistungen filtern",
    nothingInCity: (city, category) => `In ${city} haben wir keinen Anbieter für ${category} gefunden. Versuche eine andere Stadt.`,
    confirmed: "Auf der Website bestätigt", call: "Anrufen", openWebsite: "Website öffnen", goodToKnow: "Gut zu wissen", noReferral: "Ohne Überweisung", withReferral: "Mit Überweisung",
    proofTitle: "Beleg für den DEXA Body Composition Scan",
    whatItSays: "Was die Website zu DEXA sagt",
    proofConfirmed: "Die Website nennt DEXA zusammen mit Körperfett oder Muskeln, also nicht nur Knochendichte.",
    proofUnconfirmed: "Als Beleg für ein Angebot an Selbstzahler reicht das noch nicht.",
    count: (providers, places) => `${providers} Anbieter, ${places} ${places === 1 ? "Adresse" : "Adressen"}`,
    reset: "Filter löschen", unconfirmed: "unbestätigt",
    empty: "Kein Anbieter passt zu diesen Filtern. Entferne eine Leistung oder zeige auch unbestätigte Anbieter.",
    loadError: "Die Daten konnten nicht geladen werden. Bitte lade die Seite neu.",
    back: "Zurück zur Liste",
    selfPay: "Selbstzahler", referral: "Überweisung", price: "Preis",
    yes: "Ja", no: "Nein", unclear: "Unklar, bitte nachfragen", needed: "Nötig", notNeeded: "Nicht nötig",
    notMentioned: {
      blood: "Steht nicht auf der Website. Für Selbstzahler oft nicht nötig, bitte nachfragen.",
      dexa: "Steht nicht auf der Website. Weil DEXA mit Röntgen misst, kann ein medizinischer Grund nötig sein, auch für Selbstzahler.",
    },
    noPrice: "Nicht veröffentlicht",
    found: "Auf der Website gefunden", nothingFound: "Keine einzelnen Leistungen gefunden.",
    missing: "Was hier fehlt, kann trotzdem angeboten werden. Frag im Zweifel beim Anbieter nach.",
    source: "Quelle", updatedOn: "Zuletzt aktualisiert am", checkedPage: "Geprüfte Seite",
  },
  en: {
    title: "Lab search",
    subtitle: "DEXA body composition and blood tests for self-payers",
    language: "Language", city: "City", category: "Category", filter: "Filters", results: "Results", provider: "Provider", map: "Map",
    resize: "Change the width of the panel",
    toDark: "Switch to dark mode", toLight: "Switch to light mode",
    all: "All",
    showUnconfirmed: "Also show unconfirmed providers",
    chooseCategory: "Choose DEXA or Blood lab to filter by single services.",
    moreFilters: "Filter by services",
    nothingInCity: (city, category) => `We found no provider for ${category} in ${city}. Try another city.`,
    confirmed: "Confirmed on the website", call: "Call", openWebsite: "Open website", goodToKnow: "Good to know", noReferral: "No referral", withReferral: "Referral needed",
    proofTitle: "Proof of the DEXA body composition scan",
    whatItSays: "What the website says about DEXA",
    proofConfirmed: "The website names DEXA together with body fat or muscle, so it is not only a bone density scan.",
    proofUnconfirmed: "This does not yet prove an offer for self-payers.",
    count: (providers, places) => `${providers} ${providers === 1 ? "provider" : "providers"}, ${places} ${places === 1 ? "address" : "addresses"}`,
    reset: "Clear filters", unconfirmed: "unconfirmed",
    empty: "No provider matches these filters. Remove a service or also show unconfirmed providers.",
    loadError: "The data could not be loaded. Please reload the page.",
    back: "Back to the list",
    selfPay: "Self-pay", referral: "Referral", price: "Price",
    yes: "Yes", no: "No", unclear: "Unclear, please ask", needed: "Needed", notNeeded: "Not needed",
    notMentioned: {
      blood: "Not mentioned on the website. Often not needed for self-payers, please ask.",
      dexa: "Not mentioned on the website. DEXA uses X-rays, so a medical reason may be needed, also for self-payers.",
    },
    noPrice: "Not published",
    found: "Found on the website", nothingFound: "No single services found.",
    missing: "A service that is missing here may still be offered. If in doubt, ask the provider.",
    source: "Source", updatedOn: "Last updated on", checkedPage: "Checked page",
  },
  vi: {
    title: "Tìm phòng xét nghiệm",
    subtitle: "Đo thành phần cơ thể bằng DEXA và xét nghiệm máu tự trả tiền",
    language: "Ngôn ngữ", city: "Thành phố", category: "Loại", filter: "Bộ lọc", results: "Kết quả", provider: "Cơ sở", map: "Bản đồ",
    resize: "Thay đổi độ rộng của bảng",
    toDark: "Chuyển sang giao diện tối", toLight: "Chuyển sang giao diện sáng",
    all: "Tất cả",
    showUnconfirmed: "Hiện cả cơ sở chưa xác nhận",
    chooseCategory: "Chọn DEXA hoặc Xét nghiệm máu để lọc theo từng dịch vụ.",
    moreFilters: "Lọc theo dịch vụ",
    nothingInCity: (city, category) => `Chưa tìm thấy cơ sở nào cho ${category} ở ${city}. Hãy thử thành phố khác.`,
    confirmed: "Đã xác nhận trên trang web", call: "Gọi điện", openWebsite: "Mở trang web", goodToKnow: "Nên biết", noReferral: "Không cần giấy chuyển", withReferral: "Cần giấy chuyển",
    proofTitle: "Bằng chứng về dịch vụ đo thành phần cơ thể bằng DEXA",
    whatItSays: "Trang web nói gì về DEXA",
    proofConfirmed: "Trang web nhắc đến DEXA cùng với mỡ hoặc cơ, tức là không chỉ đo mật độ xương.",
    proofUnconfirmed: "Nội dung này chưa đủ để chứng minh có dịch vụ cho người tự trả tiền.",
    count: (providers, places) => `${providers} nhà cung cấp, ${places} địa chỉ`,
    reset: "Xóa bộ lọc", unconfirmed: "chưa xác nhận",
    empty: "Không có cơ sở nào phù hợp. Hãy bỏ bớt một dịch vụ hoặc hiện cả cơ sở chưa xác nhận.",
    loadError: "Không tải được dữ liệu. Vui lòng tải lại trang.",
    back: "Quay lại danh sách",
    selfPay: "Tự trả tiền", referral: "Giấy chuyển", price: "Giá",
    yes: "Có", no: "Không", unclear: "Chưa rõ, nên hỏi trước", needed: "Cần", notNeeded: "Không cần",
    notMentioned: {
      blood: "Trang web không nhắc đến. Người tự trả tiền thường không cần, nhưng nên hỏi trước.",
      dexa: "Trang web không nhắc đến. DEXA dùng tia X nên có thể cần lý do y tế, kể cả khi tự trả tiền.",
    },
    noPrice: "Không công bố",
    found: "Tìm thấy trên trang web", nothingFound: "Không tìm thấy dịch vụ cụ thể nào.",
    missing: "Dịch vụ không có ở đây vẫn có thể được cung cấp. Nếu chưa chắc, hãy hỏi cơ sở.",
    source: "Nguồn", updatedOn: "Cập nhật lần cuối ngày", checkedPage: "Trang đã kiểm tra",
  },
};

const known = (code) => code in TEXTS;
let current = [localStorage.getItem("language"), ...navigator.languages.map((code) => code.slice(0, 2)), "de"].find(known);

export const language = () => current;
export function setLanguage(code) {
  current = known(code) ? code : "de";
  localStorage.setItem("language", current);
}
export const t = (key) => TEXTS[current][key];
/** Text from the data: {"de": …, "en": …, "vi": …} */
export const pick = (texts) => texts && (texts[current] || texts.de);

/** Fill every element with data-t (text) or data-t-label (aria-label). */
export function translatePage() {
  document.documentElement.lang = current;
  document.title = t("title");
  for (const node of document.querySelectorAll("[data-t]")) node.textContent = t(node.dataset.t);
  for (const node of document.querySelectorAll("[data-t-label]")) node.setAttribute("aria-label", t(node.dataset.tLabel));
}
export const formatDate = (iso) => new Intl.DateTimeFormat(current, { dateStyle: "medium" }).format(new Date(`${iso}T12:00`));
