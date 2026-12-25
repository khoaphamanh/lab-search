/** Texts of the app. Labels of cities, categories and features are in data/catalog.json. */
const TEXTS = {
  de: {
    title: "Laborsuche",
    language: "Sprache", city: "Stadt", category: "Kategorie", filter: "Filter", results: "Ergebnisse", provider: "Anbieter", map: "Karte",
    resize: "Breite der Leiste ändern",
    toDark: "Dunkles Design einschalten", toLight: "Helles Design einschalten",
    all: "Alle",
    showUnconfirmed: "Unbestätigte Anbieter zeigen",
    aboutUnconfirmed: "Es gibt Hinweise auf das Angebot, aber keinen klaren Beleg. Vorher nachfragen.",
    aboutAll: "Suche: DEXA-Scan für Fett und Muskeln oder Bluttest auf eigene Rechnung. Eines davon wählen, um nach Leistungen zu filtern.",
    moreFilters: "Nach Leistungen filtern",
    nothingInCity: (city, category) => `In ${city} haben wir keinen Anbieter für ${category} gefunden. Versuche eine andere Stadt.`,
    confirmed: { website: "Auf der Website bestätigt", profile: "Im Profil der Praxis bestätigt", review: "Durch Google-Bewertung bestätigt" }, call: "Anrufen", openWebsite: "Website öffnen", goodToKnow: "Gut zu wissen", whyUnconfirmed: "Warum unbestätigt?", noReferral: "Ohne Überweisung", withReferral: "Mit Überweisung", referralNotMentioned: "Überweisung nicht erwähnt",
    proofTitle: { dexa: "Beleg für den DEXA Body Composition Scan", blood: "Beleg für den Bluttest" },
    whatItSays: "Was die Website zu DEXA sagt",
    whatReviewSays: "Was eine Google-Bewertung sagt",
    proofConfirmed: "Die Website nennt DEXA zusammen mit Körperfett oder Muskeln, also nicht nur Knochendichte.",
    proofUnconfirmed: "Als Beleg für ein Angebot an Selbstzahler reicht das noch nicht.",
    proofProfile: "Der Beleg steht im Profil der Praxis auf einer anderen Website.",
    proofReview: "Die Website nennt dieses Angebot nicht. Der Beleg ist eine Google-Bewertung, in der es genau beschrieben ist.",
    review: "Google-Bewertung",
    count: (providers, places) => `${providers} Anbieter, ${places} ${places === 1 ? "Adresse" : "Adressen"}`,
    reset: "Filter löschen", unconfirmed: "unbestätigt",
    empty: "Kein Anbieter passt zu diesen Filtern. Entferne eine Leistung oder zeige unbestätigte Anbieter.",
    loadError: "Die Daten konnten nicht geladen werden. Bitte lade die Seite neu.",
    back: "Zurück zur Liste",
    selfPay: "Selbstzahler", referral: "Überweisung", price: "Preis",
    yes: "Ja", no: "Nein", unclear: "Unklar, bitte nachfragen", needed: "Nötig", notNeeded: "Nicht nötig",
    notMentioned: {
      blood: "Steht nicht auf der Website. Für Selbstzahler oft nicht nötig, bitte nachfragen.",
      dexa: "Steht nicht auf der Website, bitte nachfragen.",
    },
    medicalReason: "Medizinischer Grund", showProof: "Beleg zeigen",
    reasonPersonal: "Ein eigener Grund ist nötig. Training zählt auch, reine Neugier nicht.",
    reasonNotMentioned: "Steht nicht auf der Website. Weil DEXA mit Röntgen misst, kann er nötig sein, auch für Selbstzahler.",
    noPrice: "Nicht veröffentlicht",
    found: "Gefundene Leistungen", nothingFound: "Keine einzelnen Leistungen gefunden.",
    missing: "Was hier fehlt, kann trotzdem angeboten werden. Frag im Zweifel beim Anbieter nach.",
    source: "Quelle", updatedOn: "Zuletzt aktualisiert am", checkedPage: "Geprüfte Seite",
  },
  en: {
    title: "Lab search",
    language: "Language", city: "City", category: "Category", filter: "Filters", results: "Results", provider: "Provider", map: "Map",
    resize: "Change the width of the panel",
    toDark: "Switch to dark mode", toLight: "Switch to light mode",
    all: "All",
    showUnconfirmed: "Show unconfirmed providers",
    aboutUnconfirmed: "There are signs that they offer this, but no clear proof. Ask them first.",
    aboutAll: "Search: DEXA scan for fat and muscle, or self-pay blood test. Choose one to filter by services.",
    moreFilters: "Filter by services",
    nothingInCity: (city, category) => `We found no provider for ${category} in ${city}. Try another city.`,
    confirmed: { website: "Confirmed on the website", profile: "Confirmed on the profile of the practice", review: "Confirmed by a Google review" }, call: "Call", openWebsite: "Open website", goodToKnow: "Good to know", whyUnconfirmed: "Why unconfirmed?", noReferral: "No referral", withReferral: "Referral needed", referralNotMentioned: "Referral not mentioned",
    proofTitle: { dexa: "Proof of the DEXA body composition scan", blood: "Proof of the blood test" },
    whatItSays: "What the website says about DEXA",
    whatReviewSays: "What a Google review says",
    proofConfirmed: "The website names DEXA together with body fat or muscle, so it is not only a bone density scan.",
    proofUnconfirmed: "This does not yet prove an offer for self-payers.",
    proofProfile: "The proof is on the profile of the practice on another website.",
    proofReview: "The website does not name this offer. The proof is a Google review that describes exactly this.",
    review: "Google review",
    count: (providers, places) => `${providers} ${providers === 1 ? "provider" : "providers"}, ${places} ${places === 1 ? "address" : "addresses"}`,
    reset: "Clear filters", unconfirmed: "unconfirmed",
    empty: "No provider matches these filters. Remove a service or show unconfirmed providers.",
    loadError: "The data could not be loaded. Please reload the page.",
    back: "Back to the list",
    selfPay: "Self-pay", referral: "Referral", price: "Price",
    yes: "Yes", no: "No", unclear: "Unclear, please ask", needed: "Needed", notNeeded: "Not needed",
    notMentioned: {
      blood: "Not mentioned on the website. Often not needed for self-payers, please ask.",
      dexa: "Not mentioned on the website, please ask.",
    },
    medicalReason: "Medical reason", showProof: "Show the proof",
    reasonPersonal: "You need a reason of your own. Training counts too, curiosity alone does not.",
    reasonNotMentioned: "Not mentioned on the website. DEXA uses X-rays, so it may be needed, also for self-payers.",
    noPrice: "Not published",
    found: "Services found", nothingFound: "No single services found.",
    missing: "A service that is missing here may still be offered. If in doubt, ask the provider.",
    source: "Source", updatedOn: "Last updated on", checkedPage: "Checked page",
  },
  vi: {
    title: "Tìm phòng xét nghiệm",
    language: "Ngôn ngữ", city: "Thành phố", category: "Loại", filter: "Bộ lọc", results: "Kết quả", provider: "Cơ sở", map: "Bản đồ",
    resize: "Thay đổi độ rộng của bảng",
    toDark: "Chuyển sang giao diện tối", toLight: "Chuyển sang giao diện sáng",
    all: "Tất cả",
    showUnconfirmed: "Hiện cơ sở chưa xác nhận",
    aboutUnconfirmed: "Có dấu hiệu là họ có dịch vụ này, nhưng chưa có bằng chứng rõ ràng. Nên hỏi trước.",
    aboutAll: "Tìm: đo mỡ và cơ bằng DEXA, hoặc xét nghiệm máu tự trả tiền. Chọn một loại để lọc theo dịch vụ.",
    moreFilters: "Lọc theo dịch vụ",
    nothingInCity: (city, category) => `Chưa tìm thấy cơ sở nào cho ${category} ở ${city}. Hãy thử thành phố khác.`,
    confirmed: { website: "Đã xác nhận trên trang web", profile: "Đã xác nhận qua hồ sơ của phòng khám", review: "Đã xác nhận qua đánh giá Google" }, call: "Gọi điện", openWebsite: "Mở trang web", goodToKnow: "Nên biết", whyUnconfirmed: "Vì sao chưa xác nhận?", noReferral: "Không cần giấy chuyển", withReferral: "Cần giấy chuyển", referralNotMentioned: "Không nhắc đến giấy chuyển",
    proofTitle: { dexa: "Bằng chứng về dịch vụ đo thành phần cơ thể bằng DEXA", blood: "Bằng chứng về dịch vụ xét nghiệm máu" },
    whatItSays: "Trang web nói gì về DEXA",
    whatReviewSays: "Một đánh giá Google nói gì",
    proofConfirmed: "Trang web nhắc đến DEXA cùng với mỡ hoặc cơ, tức là không chỉ đo mật độ xương.",
    proofUnconfirmed: "Nội dung này chưa đủ để chứng minh có dịch vụ cho người tự trả tiền.",
    proofProfile: "Bằng chứng nằm trong hồ sơ của phòng khám trên một trang web khác.",
    proofReview: "Trang web không nhắc đến dịch vụ này. Bằng chứng là một đánh giá Google mô tả đúng dịch vụ này.",
    review: "Đánh giá Google",
    count: (providers, places) => `${providers} nhà cung cấp, ${places} địa chỉ`,
    reset: "Xóa bộ lọc", unconfirmed: "chưa xác nhận",
    empty: "Không có cơ sở nào phù hợp. Hãy bỏ bớt một dịch vụ hoặc hiện cơ sở chưa xác nhận.",
    loadError: "Không tải được dữ liệu. Vui lòng tải lại trang.",
    back: "Quay lại danh sách",
    selfPay: "Tự trả tiền", referral: "Giấy chuyển", price: "Giá",
    yes: "Có", no: "Không", unclear: "Chưa rõ, nên hỏi trước", needed: "Cần", notNeeded: "Không cần",
    notMentioned: {
      blood: "Trang web không nhắc đến. Người tự trả tiền thường không cần, nhưng nên hỏi trước.",
      dexa: "Trang web không nhắc đến, nên hỏi trước.",
    },
    medicalReason: "Lý do y tế", showProof: "Xem bằng chứng",
    reasonPersonal: "Cần có lý do riêng. Tập luyện cũng được tính, chỉ tò mò thì không.",
    reasonNotMentioned: "Trang web không nhắc đến. DEXA dùng tia X nên có thể cần, kể cả khi tự trả tiền.",
    noPrice: "Không công bố",
    found: "Dịch vụ tìm thấy", nothingFound: "Không tìm thấy dịch vụ cụ thể nào.",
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
