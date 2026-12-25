// Power BI course: the sample dataset students download to try the course's measures in Power BI Desktop. Four CSV
// files of a made-up shop chain's sales, a star schema (frontend/public/downloads/pb/, served as they are): the Sales
// fact table and its three dimension tables. Each file's name is its table's name in Power BI. Linked from Start here
// 0.2 (content/pbcourse/start/pb-start-install.json) and above every lesson's Practise list and assignment card
// (kits.js downloads). Every number in a lesson's examples is what its measure returns on these files.
export const PB_DOWNLOADS = [
  { href: '/downloads/pb/Sales.csv', label: 'Sales.csv (the fact table, 720 sales)' },
  { href: '/downloads/pb/Products.csv', label: 'Products.csv (12 products)' },
  { href: '/downloads/pb/Stores.csv', label: 'Stores.csv (6 shops)' },
  { href: '/downloads/pb/Dates.csv', label: 'Dates.csv (1 January to 30 June 2026)' },
];
