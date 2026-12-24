// Raporu Fırat Üniversitesi bitirme projesi şablonunun ölçülerine göre Word (.docx) dosyası olarak üretir.
//
// Girdiler (hepsi docs/rapor/ altında):
//   rapor-bilgi.json      kapak, beyan, önsöz bilgileri
//   kaynakca.json         anahtar -> kaynak metni (numara, metindeki ilk atıf sırasıyla verilir)
//   bolumler/0-ozet.md    özet metni;  1..4-*.md ana bölümler;  5-ekler.md ekler
//   varliklar/*.json      tablolar, şekiller, denklemler (metinde [[TABLO:ad]] gibi yer tutucularla çağrılır)
//
// Çalıştırma:  node tools/rapor/olustur.js   ->  docs/rapor/rapor.docx (ve kontrol için rapor.pdf)
//
// İçindekiler ve listelerin sayfa numaraları, belge PDF'e çevrilip sayfalar okunarak bulunur;
// numaralar oturana kadar (en çok 4 tur) belge yeniden üretilir.
"use strict";
const fs = require("fs");
const path = require("path");
const os = require("os");
const { execFileSync, execSync } = require("child_process");

function docxYukle() {
  try { return require("docx"); } catch (_) {
    return require(path.join(execSync("npm root -g").toString().trim(), "docx"));
  }
}
const D = docxYukle();
const {
  Document, Packer, Paragraph, TextRun, AlignmentType, Table, TableRow, TableCell, WidthType, BorderStyle,
  ShadingType, ImageRun, Footer, PageNumber, NumberFormat, SectionType, LevelFormat, PositionalTab,
  VerticalAlign, TabStopType, TabStopPosition, Tab,
} = D;

const KOK = path.resolve(__dirname, "..", "..");
const RAPOR = path.join(KOK, "docs", "rapor");
const CIKTI = path.join(RAPOR, "rapor.docx");

// ---- Ölçüler (twip: 1 cm = 567) ----
const CM = 567;
const SAYFA = { genislik: 11906, yukseklik: 16838 };                       // A4
const KENAR = { top: 3 * CM, bottom: Math.round(2.5 * CM), left: Math.round(3.25 * CM), right: Math.round(2.5 * CM) };
const METIN_GENISLIGI = SAYFA.genislik - KENAR.left - KENAR.right;
const YAZI = "Times New Roman";
const PT = (p) => p * 2;                                                     // punto -> yarım punto
const GOVDE = PT(11), KUCUK = PT(10), KOD = PT(9);

// ---- Girdiler ----
const oku = (p) => fs.readFileSync(p, "utf8");
const bilgi = JSON.parse(oku(path.join(RAPOR, "rapor-bilgi.json")));
const kaynakca = JSON.parse(oku(path.join(RAPOR, "kaynakca.json")));
delete kaynakca._aciklama;
const varlik = { tablolar: {}, sekiller: {}, denklemler: {} };
const varlikKlasoru = path.join(RAPOR, "varliklar");
for (const ad of fs.existsSync(varlikKlasoru) ? fs.readdirSync(varlikKlasoru).sort() : []) {
  if (!ad.endsWith(".json")) continue;
  const v = JSON.parse(oku(path.join(varlikKlasoru, ad)));
  for (const tur of Object.keys(varlik)) Object.assign(varlik[tur], v[tur] || {});
}
const bolumDosyalari = fs.readdirSync(path.join(RAPOR, "bolumler")).filter((a) => /^\d-.*\.md$/.test(a)).sort();
const bolumMetni = (on) => {
  const ad = bolumDosyalari.find((a) => a.startsWith(on + "-"));
  return ad ? oku(path.join(RAPOR, "bolumler", ad)) : "";
};

// ---- Atıf numaraları: ilk geçiş sırasıyla ----
const atifNo = new Map();
const uyarilar = [];
const ATIF = /\[(@[^\]]+)\]/g;
for (const on of ["1", "2", "3", "4", "5"]) {
  for (const grup of bolumMetni(on).matchAll(ATIF)) {
    for (const anahtar of grup[1].split(";").map((s) => s.trim().replace(/^@/, ""))) {
      if (!(anahtar in kaynakca)) throw new Error(`Kaynakçada olmayan atıf: @${anahtar}`);
      if (!atifNo.has(anahtar)) atifNo.set(anahtar, atifNo.size + 1);
    }
  }
}
for (const k of Object.keys(kaynakca)) if (!atifNo.has(k)) uyarilar.push(`Metinde atıf yapılmayan kaynak: ${k}`);
// {{yol|biçim}}: docs/rapor/sayilar.json'dan sayı. Biçim: 0 = tam sayı (binlik noktalı), 1-3 = ondalık basamak, %1 = yüzde
const sayilar = fs.existsSync(path.join(RAPOR, "sayilar.json")) ? JSON.parse(oku(path.join(RAPOR, "sayilar.json"))) : {};
function sayiBicimle(deger, bicim) {
  const yuzde = bicim.startsWith("%");
  const basamak = Number(bicim.replace("%", "")) || 0;
  const x = yuzde ? deger * 100 : deger;
  const [tam, ondalik] = Math.abs(x).toFixed(basamak).split(".");
  const noktali = tam.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return (x < 0 ? "−" : "") + (yuzde ? "%" : "") + noktali + (ondalik ? "," + ondalik : "");
}
const sayiCevir = (metin) => metin.replace(/\{\{([a-z][\w.-]*)(?:\|(%?\d))?\}\}/g, (_, yol, bicim = "0") => {
  const deger = yol.split(".").reduce((o, k) => (o == null ? undefined : o[k]), sayilar);
  if (typeof deger !== "number") throw new Error(`sayilar.json'da sayı yok: ${yol}`);
  return sayiBicimle(deger, bicim);
});
// @@ad -> "Tablo 3.1" / "Şekil 2.2": yer tutucuların bölüm içindeki sırasından önceden hesaplanır
const etiketler = new Map();
for (const [on, no] of [["1", "1"], ["2", "2"], ["3", "3"], ["4", "4"], ["5", "E"]]) {
  const sayac = { TABLO: 0, SEKIL: 0 };
  for (const m of bolumMetni(on).matchAll(/^\[\[(TABLO|SEKIL):([\w-]+)\]\]$/gm)) {
    sayac[m[1]] += 1;
    if (etiketler.has(m[2])) throw new Error(`Aynı yer tutucu iki kez: ${m[2]}`);
    etiketler.set(m[2], `${m[1] === "TABLO" ? "Tablo" : "Şekil"} ${no}.${sayac[m[1]]}`);
  }
}
const etiketCevir = (metin) => metin.replace(/@@([\w-]+)/g, (_, ad) => {
  if (!etiketler.has(ad)) throw new Error(`Bilinmeyen tablo/şekil atfı: @@${ad}`);
  return etiketler.get(ad);
});
const atifCevir = (metin) => etiketCevir(sayiCevir(metin)).replace(ATIF, (_, ic) => {
  const nolar = ic.split(";").map((s) => {
    const n = atifNo.get(s.trim().replace(/^@/, ""));
    if (n === undefined) throw new Error(`Yalnız tablo/şekilde geçen veya tanımsız atıf: ${s.trim()}`);
    return n;
  }).sort((a, b) => a - b);
  return "[" + nolar.join(", ") + "]";
});

// ---- Satır içi biçim: **kalın**, *italik*, `kod` ----
function satirIci(metin, temel = {}) {
  const parcalar = [];
  const re = /(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`)/g;
  let son = 0;
  for (const m of atifCevir(metin).matchAll(re)) {
    if (m.index > son) parcalar.push(new TextRun({ text: m.input.slice(son, m.index), ...temel }));
    const t = m[0];
    if (t.startsWith("**")) parcalar.push(new TextRun({ text: t.slice(2, -2), bold: true, ...temel }));
    else if (t.startsWith("`")) parcalar.push(new TextRun({ text: t.slice(1, -1), font: "Courier New", size: KUCUK, ...temel, }));
    else parcalar.push(new TextRun({ text: t.slice(1, -1), italics: true, ...temel }));
    son = m.index + t.length;
  }
  const kalan = atifCevir(metin).slice(son);
  if (kalan) parcalar.push(new TextRun({ text: kalan, ...temel }));
  return parcalar;
}

const govdeParagrafi = (metin, ek = {}) => new Paragraph({
  alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 120 }, indent: { firstLine: CM },
  children: satirIci(metin), ...ek,
});

// ---- Şekil, tablo, denklem ----
function pngBoyutu(dosya) {
  const b = fs.readFileSync(dosya);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), veri: b };
}
const ince = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const kenarlik = { top: ince, bottom: ince, left: ince, right: ince };
const bosKenar = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };

function hucre(metin, genislik, { baslik = false, hizala = AlignmentType.LEFT, kenar = kenarlik, boyut = KUCUK } = {}) {
  return new TableCell({
    width: { size: genislik, type: WidthType.DXA }, borders: kenar, verticalAlign: VerticalAlign.CENTER,
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    shading: baslik ? { fill: "E7E6E6", type: ShadingType.CLEAR, color: "auto" } : undefined,
    children: String(metin).split("\n").map((satir) => new Paragraph({
      alignment: hizala, spacing: { line: 240 }, children: satirIci(satir, { size: boyut, bold: baslik || undefined }),
    })),
  });
}

function genislikler(oranlar, toplam = METIN_GENISLIGI) {
  const t = oranlar.reduce((a, b) => a + b, 0);
  const g = oranlar.map((o) => Math.floor((o / t) * toplam));
  g[g.length - 1] += toplam - g.reduce((a, b) => a + b, 0);
  return g;
}

function tabloBlogu(t, etiket) {
  const g = genislikler(t.genislik || t.sutunlar.map(() => 1));
  const sayisal = (s) => /^[\s\d.,±%\-–:()/]+$/.test(String(s)) && /\d/.test(String(s));
  const satirlar = [
    new TableRow({ tableHeader: true, children: t.sutunlar.map((s, i) => hucre(s, g[i], { baslik: true, hizala: AlignmentType.CENTER })) }),
    ...t.satirlar.map((r) => new TableRow({ cantSplit: true, children: r.map((s, i) => hucre(s, g[i], { hizala: sayisal(s) ? AlignmentType.CENTER : AlignmentType.LEFT })) })),
  ];
  const ciktilar = [
    new Paragraph({ keepNext: true, spacing: { before: 200, after: 80 }, alignment: AlignmentType.LEFT,
      children: [new TextRun({ text: `${etiket}. `, bold: true, size: KUCUK }), ...satirIci(t.baslik, { size: KUCUK })] }),
    new Table({ width: { size: METIN_GENISLIGI, type: WidthType.DXA }, columnWidths: g, rows: satirlar }),
  ];
  if (t.not) ciktilar.push(new Paragraph({ spacing: { before: 60, after: 120 }, children: satirIci(t.not, { size: PT(9) }) }));
  else ciktilar.push(new Paragraph({ spacing: { after: 120 }, children: [] }));
  return ciktilar;
}

function sekilBlogu(s, etiket) {
  const ciktilar = [];
  if (s.kutu) {
    const satirlar = s.kutu.map((satir) => new Paragraph({ spacing: { line: 240, after: satir === "" ? 0 : 40 },
      children: satirIci(satir, { size: PT(9) }) }));
    ciktilar.push(new Table({ width: { size: METIN_GENISLIGI, type: WidthType.DXA }, columnWidths: [METIN_GENISLIGI],
      rows: [new TableRow({ children: [new TableCell({ width: { size: METIN_GENISLIGI, type: WidthType.DXA }, borders: kenarlik,
        margins: { top: 120, bottom: 120, left: 160, right: 160 }, children: satirlar })] })] }));
  } else {
    const dosya = path.join(RAPOR, s.dosya);
    const { w, h, veri } = pngBoyutu(dosya);
    const enCm = Math.min(s.genislik_cm || 15, METIN_GENISLIGI / CM);
    const enPx = Math.round(enCm * 37.8);                                    // 96 dpi
    ciktilar.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 200 },
      children: [new ImageRun({ type: "png", data: veri, transformation: { width: enPx, height: Math.round((enPx * h) / w) } })] }));
  }
  ciktilar.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 80, after: 240 },
    children: [new TextRun({ text: `${etiket}. `, bold: true, size: KUCUK }), ...satirIci(s.baslik, { size: KUCUK })] }));
  return ciktilar;
}

function denklemBlogu(d, nolar) {
  return d.satirlar.map((satir, i) => new Paragraph({ spacing: { before: 60, after: 60 },
    tabStops: [{ type: TabStopType.CENTER, position: Math.round(METIN_GENISLIGI / 2) }, { type: TabStopType.RIGHT, position: METIN_GENISLIGI }],
    children: [new TextRun({ children: [new Tab()] }), ...satirIci(satir), new TextRun({ children: [new Tab(), `(${nolar[i]})`] })] }));
}

// ---- Markdown benzeri bölüm metnini Word öğelerine çevirir ----
const icindekiler = [];   // {duzey, metin, anahtar}
const sekilListesi = [], tabloListesi = [];

function bolumuCevir(md, bolumNo, { ekler = false } = {}) {
  const ogeler = [];
  const sayac = { h2: 0, h3: 0, sekil: 0, tablo: 0, denklem: 0 };
  const satirlar = md.replace(/\r/g, "").split("\n");
  let paragraf = [], liste = null, kod = null;
  const onek = ekler ? "E" : String(bolumNo);
  const bosalt = () => {
    if (paragraf.length) ogeler.push(govdeParagrafi(paragraf.join(" ")));
    paragraf = [];
    if (liste) {
      const ref = liste.sirali ? `sirali-${bolumNo}-${ogeler.length}` : "madde";
      if (liste.sirali) numaralar.push(ref);
      for (const m of liste.ogeler) ogeler.push(new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 360, after: 60 },
        numbering: { reference: ref, level: 0 }, children: satirIci(m) }));
      ogeler.push(new Paragraph({ spacing: { after: 60 }, children: [] }));
      liste = null;
    }
  };
  const metinIcinde = md;
  for (const satir of satirlar) {
    if (kod) {
      if (satir.startsWith("```")) {
        ogeler.push(...kod.map((k) => new Paragraph({ spacing: { line: 240 }, indent: { left: CM },
          children: [new TextRun({ text: k || " ", font: "Courier New", size: KOD })] })));
        kod = null;
      } else kod.push(satir);
      continue;
    }
    if (satir.startsWith("```")) { bosalt(); kod = []; continue; }
    let m;
    if ((m = satir.match(/^# (.+)/))) {
      bosalt();
      const metin = ekler ? m[1] : `${bolumNo}. ${m[1]}`;
      icindekiler.push({ duzey: 1, metin });
      ogeler.push(new Paragraph({ pageBreakBefore: true, keepNext: true, spacing: { before: 0, after: 360 },
        children: [new TextRun({ text: metin, bold: true, size: PT(14) })] }));
      continue;
    }
    if ((m = satir.match(/^## (.+)/))) {
      bosalt(); sayac.h2 += 1; sayac.h3 = 0;
      const metin = ekler ? m[1] : `${bolumNo}.${sayac.h2}. ${m[1]}`;
      icindekiler.push({ duzey: 2, metin });
      ogeler.push(new Paragraph({ keepNext: true, spacing: { before: 280, after: 140 },
        children: [new TextRun({ text: metin, bold: true, size: PT(12) })] }));
      continue;
    }
    if ((m = satir.match(/^### (.+)/))) {
      bosalt(); sayac.h3 += 1;
      const metin = `${bolumNo}.${sayac.h2}.${sayac.h3}. ${m[1]}`;
      icindekiler.push({ duzey: 3, metin });
      ogeler.push(new Paragraph({ keepNext: true, spacing: { before: 200, after: 120 },
        children: [new TextRun({ text: metin, bold: true, size: GOVDE })] }));
      continue;
    }
    if ((m = satir.match(/^\[\[(TABLO|SEKIL|DENKLEM):([\w-]+)\]\]$/))) {
      bosalt();
      const [, tur, ad] = m;
      if (tur === "TABLO") {
        let t = varlik.tablolar[ad];
        if (!t && process.env.TASLAK) t = { baslik: `(Taslak: ${ad} tablosu henüz yok)`, sutunlar: ["Bekleniyor"], satirlar: [["Deney bitince dolacak."]] };
        if (!t) throw new Error(`Tanımsız tablo: ${ad}`);
        sayac.tablo += 1; const etiket = `Tablo ${onek}.${sayac.tablo}`;
        if (etiketler.get(ad) !== etiket) throw new Error(`Etiket uyuşmazlığı: ${ad}`);
        if (!ekler && !metinIcinde.includes("@@" + ad)) uyarilar.push(`${etiket} (${ad}) metinde anılmıyor`);
        tabloListesi.push({ metin: `${etiket}. ${atifCevir(t.baslik).replace(/[*`]/g, "")}` });
        ogeler.push(...tabloBlogu(t, etiket));
      } else if (tur === "SEKIL") {
        let s = varlik.sekiller[ad];
        if (!s && process.env.TASLAK) s = { baslik: `(Taslak: ${ad} şekli henüz yok)`, kutu: ["Şekil hazırlanıyor."] };
        if (!s) throw new Error(`Tanımsız şekil: ${ad}`);
        sayac.sekil += 1; const etiket = `Şekil ${onek}.${sayac.sekil}`;
        if (etiketler.get(ad) !== etiket) throw new Error(`Etiket uyuşmazlığı: ${ad}`);
        if (!ekler && !metinIcinde.includes("@@" + ad)) uyarilar.push(`${etiket} (${ad}) metinde anılmıyor`);
        sekilListesi.push({ metin: `${etiket}. ${atifCevir(s.baslik).replace(/[*`]/g, "")}` });
        ogeler.push(...sekilBlogu(s, etiket));
      } else {
        const d = varlik.denklemler[ad]; if (!d) throw new Error(`Tanımsız denklem: ${ad}`);
        const nolar = d.satirlar.map(() => { sayac.denklem += 1; return `${onek}.${sayac.denklem}`; });
        ogeler.push(...denklemBlogu(d, nolar));
      }
      continue;
    }
    if ((m = satir.match(/^- (.+)/))) {
      if (paragraf.length) { ogeler.push(govdeParagrafi(paragraf.join(" "))); paragraf = []; }
      if (liste && liste.sirali) bosalt();
      liste = liste || { sirali: false, ogeler: [] }; liste.ogeler.push(m[1]); continue;
    }
    if ((m = satir.match(/^\d+\. (.+)/))) {
      if (paragraf.length) { ogeler.push(govdeParagrafi(paragraf.join(" "))); paragraf = []; }
      if (liste && !liste.sirali) bosalt();
      liste = liste || { sirali: true, ogeler: [] }; liste.ogeler.push(m[1]); continue;
    }
    if (/^\s+\S/.test(satir) && liste) { liste.ogeler[liste.ogeler.length - 1] += " " + satir.trim(); continue; }
    if (!satir.trim()) { bosalt(); continue; }
    if (liste) bosalt();
    paragraf.push(satir.trim());
  }
  bosalt();
  return ogeler;
}
const numaralar = [];

// ---- Ön bölümler ----
const ortali = (metin, boyut, ek = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, ...ek,
  children: [new TextRun({ text: metin, size: boyut, bold: ek.bold })] });
const bosluk = (n) => Array.from({ length: n }, () => new Paragraph({ children: [] }));
const onBaslik = (metin) => {
  icindekiler.push({ duzey: 1, metin, on: true });
  return new Paragraph({ pageBreakBefore: true, alignment: AlignmentType.CENTER, spacing: { after: 360 },
    children: [new TextRun({ text: metin, bold: true, size: PT(14) })] });
};

function dizinSatiri(metin, sayfa, girinti) {
  return new Paragraph({ spacing: { after: 60 }, indent: { left: girinti, right: 500 },
    tabStops: [{ type: TabStopType.RIGHT, position: METIN_GENISLIGI, leader: "dot" }], children: [
    new TextRun({ text: metin, size: GOVDE }),
    new TextRun({ size: GOVDE, children: [new Tab(), String(sayfa ?? "")] }),
  ] });
}

function kapak() {
  return [
    ortali("T.C.", PT(14), { bold: true }), ortali(bilgi.universite, PT(14), { bold: true }), ortali(bilgi.bolum, PT(14), { bold: true }),
    ...bosluk(6),
    ortali(bilgi.baslik, PT(18), { bold: true }),
    ...bosluk(2), ortali(bilgi.ders, PT(12)),
    ...bosluk(4), ...bilgi.yazarlar.map((y) => ortali(y, PT(13), { bold: true })),
    ...bosluk(8), ortali(bilgi.ay_yil, PT(12), { bold: true }),
  ];
}

function icKapak() {
  const satir = (etiket, deger) => new Paragraph({ spacing: { after: 160 }, children: [
    new TextRun({ text: etiket, bold: true, size: GOVDE }), new TextRun({ text: " " + deger, size: GOVDE })] });
  return [
    new Paragraph({ pageBreakBefore: true, alignment: AlignmentType.CENTER, spacing: { after: 120 },
      children: [new TextRun({ text: "T.C.", bold: true, size: PT(12) })] }),
    ortali(bilgi.universite, PT(12), { bold: true }), ortali(bilgi.bolum, PT(12), { bold: true }), ...bosluk(4),
    satir("Başlığı:", bilgi.baslik), satir("Yazarları:", bilgi.yazarlar.join(", ")),
    satir("Ders:", bilgi.ders), satir("Proje Danışmanı:", bilgi.danisman), satir("Teslim Tarihi:", bilgi.teslim_tarihi),
  ];
}

function beyan() {
  return [onBaslik("Beyan"), govdeParagrafi(`Fırat Üniversitesi bitirme projesi yazım kurallarına uygun olarak hazırladığımız “${bilgi.baslik}” başlıklı proje dokümanımızın içindeki bütün bilgilerin doğru olduğunu, bilgilerin üretilmesi ve sunulmasında bilimsel etik kurallarına uygun davrandığımızı, kullandığımız bütün kaynakları atıf yaparak belirttiğimizi, maddi ve manevi desteği olan tüm kurum/kuruluş ve kişileri belirttiğimizi, burada sunduğumuz veri ve bilgileri unvan almak amacıyla daha önce hiçbir şekilde kullanmadığımızı beyan ederiz.`),
    ...bosluk(2), new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ text: bilgi.teslim_tarihi, size: GOVDE })] }),
    ...bilgi.yazarlar.map((y) => new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ text: y, size: GOVDE })] }))];
}

function onsoz() {
  return [onBaslik("Önsöz"), ...bilgi.onsoz.map((p) => govdeParagrafi(p)), ...bosluk(1),
    ...bilgi.yazarlar.map((y) => new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ text: y, size: GOVDE })] })),
    new Paragraph({ alignment: AlignmentType.LEFT, children: [new TextRun({ text: bilgi.sehir_yil, size: GOVDE })] })];
}

function ozet() {
  const metin = bolumMetni("0").split("\n").filter((s) => s.trim() && !s.startsWith("#"));
  const p = (t, ek = {}) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 300 }, indent: { firstLine: CM }, ...ek,
    children: satirIci(t, { size: KUCUK }) });
  return [onBaslik("Özet"), ortali(bilgi.baslik, PT(11), { bold: true }), ortali(bilgi.yazarlar.join(", "), KUCUK),
    ortali(`${bilgi.universite}, ${bilgi.bolum}`, KUCUK, { spacing: { after: 240 } }), ...metin.map((t) => p(t)),
    new Paragraph({ spacing: { before: 200 }, children: [new TextRun({ text: "Anahtar Kelimeler: ", bold: true, size: KUCUK }),
      new TextRun({ text: bilgi.anahtar_kelimeler.join(", "), size: KUCUK })] })];
}

function simgeler() {
  const s = varlik.tablolar.simgeler;
  const g = genislikler([1, 4]);
  return [onBaslik("Simgeler ve Kısaltmalar"), new Table({ width: { size: METIN_GENISLIGI, type: WidthType.DXA }, columnWidths: g,
    rows: s.satirlar.map((r) => new TableRow({ children: r.map((h, i) => hucre(h, g[i], { kenar: { top: bosKenar, bottom: bosKenar, left: bosKenar, right: bosKenar }, boyut: GOVDE, baslik: false })) })) })];
}

function kaynaklar() {
  icindekiler.push({ duzey: 1, metin: "Kaynaklar" });
  const sirali = [...atifNo.entries()].sort((a, b) => a[1] - b[1]);
  return [new Paragraph({ pageBreakBefore: true, spacing: { after: 360 }, children: [new TextRun({ text: "Kaynaklar", bold: true, size: PT(14) })] }),
    ...sirali.map(([k, n]) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { line: 276, after: 120 },
      indent: { left: Math.round(0.9 * CM), hanging: Math.round(0.9 * CM) },
      children: [new TextRun({ text: `[${n}]`, size: GOVDE }), new TextRun({ size: GOVDE, children: [new D.Tab(), kaynakca[k]] })] }))];
}

// ---- Belgeyi kur ----
function belgeKur(sayfalar) {
  icindekiler.length = 0; sekilListesi.length = 0; tabloListesi.length = 0; numaralar.length = 0;
  const on = [beyan(), onsoz()].flat();
  // İçindekiler ve listeler ana metin çevrildikten sonra doldurulur; önce ana metni çevir.
  const ozetOgeleri = ozet();
  const ana = [];
  for (const [i, no] of [["1", 1], ["2", 2], ["3", 3], ["4", 4]]) ana.push(...bolumuCevir(bolumMetni(i), no));
  const kaynakOgeleri = kaynaklar();
  const ekOgeleri = bolumMetni("5") ? bolumuCevir(bolumMetni("5"), 5, { ekler: true }) : [];
  // Ön bölümlerin içindekiler sırası: Önsöz'den sonra gelenler
  const onBasliklar = ["Önsöz", "İçindekiler", "Özet", "Şekiller Listesi", "Tablolar Listesi", "Simgeler ve Kısaltmalar"];
  const anaGirdiler = icindekiler.filter((g) => !g.on);
  const dizin = [...onBasliklar.map((m) => ({ duzey: 1, metin: m, on: true })), ...anaGirdiler];
  const no = (m) => (sayfalar ? sayfalar[m] : "");
  const icOgeler = [onBaslik("İçindekiler"), ...dizin.map((g) => dizinSatiri(g.metin, no(g.metin), (g.duzey - 1) * Math.round(0.6 * CM)))];
  const sekOgeler = [onBaslik("Şekiller Listesi"), ...sekilListesi.map((g) => dizinSatiri(g.metin, no(g.metin), 0))];
  const tabOgeler = [onBaslik("Tablolar Listesi"), ...tabloListesi.map((g) => dizinSatiri(g.metin, no(g.metin), 0))];
  const footer = (bicim) => new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
    children: [new TextRun({ children: [PageNumber.CURRENT], size: GOVDE })] })] });
  const sayfa = { size: { width: SAYFA.genislik, height: SAYFA.yukseklik }, margin: KENAR };
  return {
    dizin,
    belge: new Document({
      creator: bilgi.yazarlar.join(", "), title: bilgi.baslik,
      styles: { default: { document: { run: { font: YAZI, size: GOVDE }, paragraph: { spacing: { after: 0 } } } } },
      numbering: { config: [
        { reference: "madde", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: Math.round(1.27 * CM), hanging: Math.round(0.5 * CM) } } } }] },
        ...numaralar.map((ref) => ({ reference: ref, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: Math.round(1.27 * CM), hanging: Math.round(0.6 * CM) } } } }] })),
      ] },
      sections: [
        { properties: { page: sayfa }, children: kapak() },
        { properties: { type: SectionType.NEXT_PAGE, page: { ...sayfa, pageNumbers: { start: 2, formatType: NumberFormat.LOWER_ROMAN } } },
          footers: { default: footer() }, children: [...icKapak(), ...on, ...icOgeler, ...ozetOgeleri, ...sekOgeler, ...tabOgeler, ...simgeler()] },
        { properties: { type: SectionType.NEXT_PAGE, page: { ...sayfa, pageNumbers: { start: 1, formatType: NumberFormat.DECIMAL } } },
          footers: { default: footer() }, children: [...ana, ...kaynakOgeleri, ...ekOgeleri] },
      ],
    }),
  };
}

// ---- PDF'ten sayfa numaralarını bul ----
const normal = (s) => s.replace(/[\u2026.]{2,}.*$/, "").replace(/\s+/g, " ").trim();
function sayfaNumaralari(pdf, dizin) {
  const adet = Number(execFileSync("pdfinfo", [pdf]).toString().match(/Pages:\s+(\d+)/)[1]);
  const sayfalar = [];
  for (let i = 1; i <= adet; i++) {
    const metin = execFileSync("pdftotext", ["-f", String(i), "-l", String(i), pdf, "-"]).toString();
    const satirlar = metin.split("\n").map((s) => s.trim()).filter(Boolean);
    const nolar = satirlar.filter((s) => /^([ivxlc]+|\d+)$/.test(s));
    sayfalar.push({ ilk: satirlar[0] || "", numara: nolar[nolar.length - 1] || "?", duz: satirlar.join(" ").replace(/\s+/g, " ") });
  }
  const sonuc = {};
  let bas = 0;
  const bul = (metin, yeniSayfa) => {
    const aranan = metin.replace(/\s+/g, " ").slice(0, 70);
    for (let i = bas; i < sayfalar.length; i++) {
      const tamam = yeniSayfa ? sayfalar[i].ilk.replace(/\s+/g, " ") === aranan.trim() || sayfalar[i].duz.startsWith(aranan) : sayfalar[i].duz.includes(aranan);
      if (tamam) { if (yeniSayfa) bas = i; return sayfalar[i].numara; }
    }
    return undefined;
  };
  const anaBas = sayfalar.findIndex((s, i) => i > 0 && s.ilk.startsWith("1. "));
  for (const g of dizin) {
    if (g.on) { bas = 0; sonuc[g.metin] = bul(g.metin, true); continue; }
    if (g.duzey === 1) { bas = Math.max(bas, anaBas); sonuc[g.metin] = bul(g.metin, true); }
    else sonuc[g.metin] = bul(g.metin, false);
    if (sonuc[g.metin] === undefined) uyarilar.push(`Sayfası bulunamadı: ${g.metin}`);
  }
  // Şekil ve tablo başlıkları: ana metinden itibaren ara
  for (const g of [...sekilListesi, ...tabloListesi]) {
    bas = anaBas; sonuc[g.metin] = bul(g.metin.slice(0, 60), false);
    if (sonuc[g.metin] === undefined) uyarilar.push(`Sayfası bulunamadı: ${g.metin}`);
  }
  return { sonuc, adet, anaBas, sayfalar };
}

async function yaz(sayfalar) {
  const { belge, dizin } = belgeKur(sayfalar);
  fs.writeFileSync(CIKTI, await Packer.toBuffer(belge));
  try { execFileSync("zip", ["-qd", CIKTI, "*/"], { stdio: "ignore" }); } catch (_) { /* klasör girdisi yoksa sorun değil */ }
  return dizin;
}

function pdfeCevir() {
  const gecici = fs.mkdtempSync(path.join(os.tmpdir(), "rapor-"));
  execFileSync("soffice", ["--headless", `-env:UserInstallation=file://${gecici}/profil`, "--convert-to", "pdf", "--outdir", gecici, CIKTI], { stdio: "ignore" });
  const pdf = path.join(RAPOR, "rapor.pdf");
  fs.copyFileSync(path.join(gecici, "rapor.pdf"), pdf);
  fs.rmSync(gecici, { recursive: true, force: true });
  return pdf;
}

(async () => {
  let sayfalar = null, onceki = "";
  for (let tur = 1; tur <= 4; tur++) {
    uyarilar.length = 0;
    const dizin = await yaz(sayfalar);
    const pdf = pdfeCevir();
    const bulunan = sayfaNumaralari(pdf, dizin);
    const imza = JSON.stringify(bulunan.sonuc);
    if (imza === onceki) {
      const ana = bulunan.sayfalar.slice(bulunan.anaBas);
      console.log(`Tamam (${tur}. tur): ${bulunan.adet} sayfa, ana metin ${ana.length} sayfa -> ${path.relative(KOK, CIKTI)}`);
      break;
    }
    onceki = imza; sayfalar = bulunan.sonuc;
  }
  for (const u of [...new Set(uyarilar)]) console.log("UYARI:", u);
})().catch((e) => { console.error(e.message); process.exit(1); });
