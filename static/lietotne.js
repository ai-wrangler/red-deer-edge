// Lapas strādā arī bez šī faila. Tas tikai saīsina ceļu: mazāk klikšķu un mazāk lieku lauku.

// 1. Saraksts: izvēlnes maiņa uzreiz atlasa, bez pogas „Atlasīt”.
const filtri = document.querySelector("[data-filtri]");
if (filtri) {
  for (const izvelne of filtri.querySelectorAll("select")) {
    izvelne.addEventListener("change", () => filtri.requestSubmit());
  }
}

// 2. Forma: „Klase” ir tikai staltbriedim, „Bullis Nr.” – tikai bullim.
const forma = document.querySelector("[data-forma]");
if (forma) {
  const { suga, klase, bullis } = forma.elements;

  const radit = (lauks, vajag) => {
    // Lauku ar kļūdu nekad neslēpj, citādi nebūtu redzams, kas jāizlabo.
    const redzams = vajag || lauks.getAttribute("aria-invalid") === "true";
    lauks.closest(".lauks").hidden = !redzams;
    if (!redzams) lauks.value = "";
  };

  const atjaunot = () => {
    radit(klase, suga.value === "staltbriedis");
    radit(bullis, suga.value === "staltbriedis" && klase.value.includes("bullis"));
  };

  forma.addEventListener("change", atjaunot);
  atjaunot();

  // Pēc neveiksmīgas saglabāšanas uzreiz parāda un nolasa kļūdu kopsavilkumu.
  document.querySelector("[data-kludas]")?.focus();
}

// 3. „Jautā Claude”: kopēšanas pogas.
for (const poga of document.querySelectorAll("[data-kopet]")) {
  const teksts = poga.textContent;
  poga.hidden = false;
  poga.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(poga.dataset.kopet);
      poga.textContent = "Nokopēts";
    } catch {
      poga.textContent = "Iezīmē ar roku";
    }
    setTimeout(() => { poga.textContent = teksts; }, 2000);
  });
}
