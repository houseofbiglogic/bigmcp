import { defineConfig, type DefaultTheme } from "vitepress";

// The module version these pages describe. Set by hand: update it at every release,
// to the `version` in __manifest__.py.
const VERSION = "19.0.2.0.23";
const CHANGELOG_URL = "https://github.com/houseofbiglogic/bigmcp/blob/19.0/CHANGELOG.rst";

// One entry per page: [file, English title, Turkish title].
type Page = [file: string, en: string, tr: string];
// One entry per sidebar group: [English title, Turkish title, pages].
type Group = [en: string, tr: string, pages: Page[]];

// The single source of both sidebars. Add a page here once, with both titles.
const GROUPS: Group[] = [
  ["Getting started", "Başlangıç", [
    ["installation", "Installation", "Kurulum"],
    ["roles", "MCP roles", "MCP rolleri"],
    ["api_keys", "API keys", "API anahtarları"],
    ["connect", "Connecting the assistant", "Asistanı bağlama"],
  ]],
  ["Using the assistant", "Asistanı kullanma", [
    ["capabilities", "What the assistant can do", "Asistan neler yapabilir?"],
    ["records_in_chat", "Records in the chat", "Sohbet içinde kayıtlar"],
    ["files", "Reading files", "Dosya okuma"],
    ["permissions", "Permissions in Claude", "Claude'daki izinler"],
  ]],
  ["Configuration", "Yapılandırma", [
    ["settings", "Settings", "Ayarlar"],
    ["card_layouts", "Card layouts", "Kart düzenleri"],
    ["notes", "MCP notes", "MCP notları"],
    ["prompts", "Prompts", "Hazır komutlar"],
    ["change_log", "Change log", "Değişiklik kaydı"],
    ["security", "Security", "Güvenlik"],
    ["troubleshooting", "Troubleshooting", "Sorun giderme"],
  ]],
  ["Technical reference", "Teknik başvuru", [
    ["architecture", "Architecture", "Mimari"],
    ["protocol", "MCP protocol support", "MCP protokol desteği"],
    ["tools", "Tool reference", "Araç başvurusu"],
    ["a2ui", "A2UI and MCP Apps", "A2UI ve MCP Apps"],
    ["view_tools", "Tools of the embedded view", "Gömülü ekranın araçları"],
    ["access_control", "Access control and logging", "Erişim denetimi ve günlükler"],
    ["limits", "Limits", "Sınırlar"],
    ["development", "Development and tests", "Geliştirme ve testler"],
  ]],
];

// Builds the sidebar of one language: English links at the root, Turkish ones under /tr/.
function sidebar(lang: "en" | "tr"): DefaultTheme.SidebarItem[] {
  const prefix = lang === "tr" ? "/tr/" : "/";
  return GROUPS.map(([en, tr, pages]) => ({
    text: lang === "tr" ? tr : en,
    items: pages.map(([file, enTitle, trTitle]) => ({
      text: lang === "tr" ? trTitle : enTitle,
      link: prefix + file,
    })),
  }));
}

export default defineConfig({
  cleanUrls: true,
  head: [["link", { rel: "icon", type: "image/png", href: "/favicon.png" }]],
  markdown: {
    anchor: {
      // Same heading anchors as GitHub, so in-page links work in both places.
      slugify: (text) =>
        text.trim().toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu, "").replace(/\s/g, "-"),
    },
    config(md) {
      // Inline code such as `{{ record.name }}` is documentation, not a Vue expression.
      const renderInlineCode = md.renderer.rules.code_inline!;
      md.renderer.rules.code_inline = (...args) =>
        renderInlineCode(...args).replace("<code", "<code v-pre");
    },
  },
  themeConfig: {
    logo: { light: "/logo.png", dark: "/logo-dark.png" },
    outline: [2, 3],
    search: {
      provider: "local",
      options: {
        locales: {
          tr: {
            translations: {
              button: { buttonText: "Ara", buttonAriaLabel: "Ara" },
              modal: {
                displayDetails: "Ayrıntılı listeyi göster",
                resetButtonTitle: "Aramayı temizle",
                backButtonTitle: "Aramayı kapat",
                noResultsText: "Sonuç bulunamadı:",
                footer: {
                  selectText: "seç",
                  selectKeyAriaLabel: "enter",
                  navigateText: "gezin",
                  navigateUpKeyAriaLabel: "yukarı ok",
                  navigateDownKeyAriaLabel: "aşağı ok",
                  closeText: "kapat",
                  closeKeyAriaLabel: "escape",
                },
              },
            },
          },
        },
      },
    },
  },
  locales: {
    root: {
      label: "English",
      lang: "en-US",
      title: "BigMCP",
      description: "Connect Claude to Odoo 19 over the Model Context Protocol",
      themeConfig: {
        nav: [
          { text: "Installation", link: "/installation" },
          { text: "Technical reference", link: "/architecture" },
          { text: VERSION, link: CHANGELOG_URL },
        ],
        sidebar: sidebar("en"),
        footer: {
          message: "Released under the LGPL-3 License.",
          copyright: 'Built by <a href="https://biglogic.tech">Biglogic</a>',
        },
      },
    },
    tr: {
      label: "Türkçe",
      lang: "tr-TR",
      link: "/tr/",
      title: "BigMCP",
      description: "Claude'u Model Context Protocol ile Odoo 19'a bağlayın",
      themeConfig: {
        nav: [
          { text: "Kurulum", link: "/tr/installation" },
          { text: "Teknik başvuru", link: "/tr/architecture" },
          { text: VERSION, link: CHANGELOG_URL },
        ],
        sidebar: sidebar("tr"),
        footer: {
          message: "LGPL-3 lisansı ile yayımlanmıştır.",
          copyright: '<a href="https://biglogic.tech">Biglogic</a> tarafından geliştirilmiştir',
        },
        outline: { level: [2, 3], label: "Bu sayfada" },
        docFooter: { prev: "Önceki sayfa", next: "Sonraki sayfa" },
        darkModeSwitchLabel: "Görünüm",
        lightModeSwitchTitle: "Açık temaya geç",
        darkModeSwitchTitle: "Koyu temaya geç",
        sidebarMenuLabel: "Menü",
        returnToTopLabel: "Başa dön",
        langMenuLabel: "Dili değiştir",
        skipToContentLabel: "İçeriğe geç",
      },
    },
  },
});
