import type { LoadStatus, RiskFlag } from './types';

export type Lang = 'uz' | 'ru' | 'en';

export interface Dict {
  appName: string;
  tagline: string;
  search: string;
  searchPlaceholder: string;
  shift: string;
  client: string;
  selectCarrier: string;
  inbox: string;
  loadCard: string;
  driverPanel: string;
  trust: string;
  pickup: string;
  delivery: string;
  brokerOffer: string;
  perMile: string;
  profitCalc: string;
  deadhead: string;
  fuel: string;
  netEst: string;
  rpm: string;
  low: string;
  brokerCheck: string;
  mcActive: string;
  draftEn: string;
  edit: string;
  approveSend: string;
  approved: string;
  assignLoad: string;
  assigned: string;
  connected: string;
  lastStatus: string;
  minAgo: string;
  noDriver: string;
  supervisor: string;
  dispatcherDesk: string;
  today: string;
  activeLoads: string;
  delayed: string;
  unanswered: string;
  redBroker: string;
  dispatcherCol: string;
  loadsCol: string;
  avgReply: string;
  approvalRate: string;
  flags: string;
  flagSlowReply: string;
  flagHighEdit: string;
  reportPdf: string;
  min: string;
  none: string;
  status: Record<LoadStatus, string>;
  risk: Record<RiskFlag, string>;
  equipment: Record<string, string>;
  langName: string;
  lowConfidence: string;
  needsReview: string;
  source: string;
  profit: string;
  miles: string;
  saved: string;
  sendError: string;
  // New modal & feature strings
  addNewLoad: string;
  parseWithAi: string;
  parsing: string;
  sampleBrokerEmail: string;
  inputMethod: string;
  inputPaste: string;
  inputOcr: string;
  inputVoice: string;
  sourceSpansTitle: string;
  counterOffer: string;
  acceptOffer: string;
  brokerVerification: string;
  safetyRating: string;
  bondStatus: string;
  doubleBrokerRisk: string;
  tollsEst: string;
  grossRpm: string;
  historicAvg: string;
  driverActions: string;
  driverSendStatus: string;
  driverAccepted: string;
  driverLoaded: string;
  driverInTransit: string;
  driverArrived: string;
  driverDelivered: string;
  driverIssue: string;
  uploadDoc: string;
  brokerUpdateDraft: string;
  copyUpdate: string;
  copied: string;
  shiftReportTitle: string;
  exportReport: string;
  close: string;
}

const dict: Record<Lang, Dict> = {
  uz: {
    appName: 'LGS Dispatch',
    tagline: 'AQSh yuk tashuvchi BPO AI ish stoli',
    search: 'Qidirish',
    searchPlaceholder: 'Yuk, broker, shahar, MC...',
    shift: 'Smena 17:00–03:00 (AQSh Sharqiy vaqti)',
    client: 'Mijoz tashuvchi',
    selectCarrier: 'Tashuvchini tanlang',
    inbox: 'KIRUVCHI YUKLAR',
    loadCard: 'YUK KARTOCHKASI (LOAD COPILOT)',
    driverPanel: 'HAYDOVCHI VA AVTOPARK',
    trust: 'AI ishonchi',
    pickup: 'Olish (Pickup)',
    delivery: 'Yetkazish (Delivery)',
    brokerOffer: 'Broker taklifi',
    perMile: 'miliga',
    profitCalc: 'Daromad va xarajat hisobi',
    deadhead: 'Bo\'sh yurish (Deadhead)',
    fuel: 'Yoqilg\'i xarajati',
    netEst: 'Taxminiy sof foyda',
    rpm: 'Mil boshiga sof stavka',
    low: 'past stavka',
    brokerCheck: 'FMCSA Broker tekshiruvi',
    mcActive: 'MC litsenziyasi faol',
    draftEn: 'Brokerga inglizcha javob qoralamasi',
    edit: 'Tahrirlash',
    approveSend: 'Tasdiqlab yuborish',
    approved: 'Yuborildi ✔',
    assignLoad: 'Haydovchiga yukni biriktirish',
    assigned: 'Biriktirildi',
    connected: 'ulangan',
    lastStatus: 'Oxirgi holat',
    minAgo: 'daq oldin',
    noDriver: 'Haydovchi biriktirilmagan',
    supervisor: 'Supervayzer Konsoli',
    dispatcherDesk: 'Dispetcher Ish Stoli',
    today: 'Bugun',
    activeLoads: 'Faol yuklar',
    delayed: 'Muammoli / Kechikkan',
    unanswered: 'Javobsiz xabarlar (>30 daq)',
    redBroker: 'Xavfli (Qizil) brokerlar',
    dispatcherCol: 'Dispetcher',
    loadsCol: 'Yuklar',
    avgReply: 'O\'rt. javob vaqti',
    approvalRate: 'AI qoralamani qabul qilish',
    flags: 'Nazorat belgilari',
    flagSlowReply: 'Javob sekin',
    flagHighEdit: 'Ko\'p tahrir',
    reportPdf: 'Smena hisobotini yuklash',
    min: 'daq',
    none: '—',
    status: {
      new: 'Yangi',
      negotiating: 'Kelishuvda',
      assigned: 'Biriktirilgan',
      in_transit: 'Yo\'lda',
      delivered: 'Yetkazildi',
      problem: 'Muammo',
    },
    risk: {
      green: 'Ishonchli (FMCSA tasdiqlangan)',
      yellow: 'Ehtiyotkorlik (Yangi MC)',
      red: 'Yuqori Xavf (Bond bekor qilingan)',
    },
    equipment: {
      dry_van: '53\' Dry Van',
      reefer: '53\' Reefer (Sovutkich)',
      flatbed: 'Flatbed',
      step_deck: 'Step Deck',
      power_only: 'Power Only',
      box_truck: 'Box Truck',
      cargo_van: 'Cargo Van',
      other: 'Boshqa',
    },
    langName: 'O\'zbekcha',
    lowConfidence: 'Past ishonch darajasi — dispetcher tekshiruvi talab etiladi',
    needsReview: 'Tekshirish shart',
    source: 'Manba xabar',
    profit: 'Kutilayotgan foyda',
    miles: 'mil',
    saved: 'Saqlandi',
    sendError: 'Yuborishda xato',
    addNewLoad: '+ Yangi Xabar / Yuk Qo\'shish',
    parseWithAi: 'AI bilan ajratish va tahlil qilish',
    parsing: 'Tahlil qilinmoqda...',
    sampleBrokerEmail: 'Namuna broker emailini joylashtirish',
    inputMethod: 'Kiritish usuli',
    inputPaste: 'Matn / Email',
    inputOcr: 'OCR Skrinshot',
    inputVoice: 'Ovozli xabar',
    sourceSpansTitle: 'Manba matndagi dalillar',
    counterOffer: 'Qarshi taklif',
    acceptOffer: 'Stavkani qabul qilish',
    brokerVerification: 'FMCSA Broker Tekshiruvi',
    safetyRating: 'Xavfsizlik reytingi',
    bondStatus: 'BMC-84 Kafillik (Bond)',
    doubleBrokerRisk: 'Qayta sotish xavfi (Double Brokering)',
    tollsEst: 'Pullik yo\'llar taxmini',
    grossRpm: 'Yalpi stavka (Gross RPM)',
    historicAvg: '90 kunlik o\'rtacha ko\'rsatkich',
    driverActions: 'Haydovchi Tezkor Harakatlari (Telegram)',
    driverSendStatus: 'Status yuborish',
    driverAccepted: 'Qabul qildim',
    driverLoaded: 'Yuklab oldim (BOL)',
    driverInTransit: 'Yo\'ldaman',
    driverArrived: 'Yetib keldim',
    driverDelivered: 'Tushirildi (POD)',
    driverIssue: 'Muammo / Kechikish',
    uploadDoc: 'Hujjat rasmini yuklash',
    brokerUpdateDraft: 'Broker uchun Check-Call xati',
    copyUpdate: 'Nusxa olish',
    copied: 'Nusxalandi ✔',
    shiftReportTitle: 'Smena hisoboti (17:00–03:00)',
    exportReport: 'Hisobotni yuklab olish (TXT / PDF)',
    close: 'Yopish',
  },
  ru: {
    appName: 'LGS Dispatch',
    tagline: 'AI рабочее место диспетчера BPO для рынка США',
    search: 'Поиск',
    searchPlaceholder: 'Груз, брокер, город, MC...',
    shift: 'Смена 17:00–03:00 (EST)',
    client: 'Клиент-перевозчик',
    selectCarrier: 'Выберите перевозчика',
    inbox: 'ВХОДЯЩИЕ ГРУЗЫ',
    loadCard: 'КАРТОЧКА ГРУЗА (LOAD COPILOT)',
    driverPanel: 'ВОДИТЕЛЬ И АВТОПАРК',
    trust: 'Доверие AI',
    pickup: 'Забор (Pickup)',
    delivery: 'Доставка (Delivery)',
    brokerOffer: 'Предложение брокера',
    perMile: 'за милю',
    profitCalc: 'Расчет рентабельности',
    deadhead: 'Порожний пробег (Deadhead)',
    fuel: 'Расход топлива',
    netEst: 'Чистая прибыль (оценка)',
    rpm: 'Чистая ставка за милю (RPM)',
    low: 'низкая ставка',
    brokerCheck: 'Проверка брокера FMCSA',
    mcActive: 'MC лицензия активна',
    draftEn: 'Черновик ответа брокеру (EN)',
    edit: 'Редактировать',
    approveSend: 'Утвердить и отправить',
    approved: 'Отправлено ✔',
    assignLoad: 'Назначить водителя',
    assigned: 'Назначен',
    connected: 'подключен',
    lastStatus: 'Посл. статус',
    minAgo: 'мин назад',
    noDriver: 'Водитель не назначен',
    supervisor: 'Панель супервайзера',
    dispatcherDesk: 'Стол диспетчера',
    today: 'Сегодня',
    activeLoads: 'Активные грузы',
    delayed: 'Задержки / Проблемы',
    unanswered: 'Без ответа (>30 мин)',
    redBroker: 'Опасные брокеры',
    dispatcherCol: 'Диспетчер',
    loadsCol: 'Грузы',
    avgReply: 'Ср. время ответа',
    approvalRate: 'Принятие черновиков AI',
    flags: 'Флаги',
    flagSlowReply: 'Медленный ответ',
    flagHighEdit: 'Много правок',
    reportPdf: 'Скачать отчет смены',
    min: 'мин',
    none: '—',
    status: {
      new: 'Новый',
      negotiating: 'Переговоры',
      assigned: 'Назначен',
      in_transit: 'В пути',
      delivered: 'Доставлен',
      problem: 'Проблема',
    },
    risk: {
      green: 'Надежный (FMCSA OK)',
      yellow: 'Внимание (Новый MC)',
      red: 'Высокий риск (Бонд аннулирован)',
    },
    equipment: {
      dry_van: '53\' Dry Van',
      reefer: '53\' Reefer',
      flatbed: 'Flatbed',
      step_deck: 'Step Deck',
      power_only: 'Power Only',
      box_truck: 'Box Truck',
      cargo_van: 'Cargo Van',
      other: 'Другое',
    },
    langName: 'Русский',
    lowConfidence: 'Низкая уверенность — требуется проверка диспетчера',
    needsReview: 'Нужна проверка',
    source: 'Исходный текст',
    profit: 'Прибыль',
    miles: 'миль',
    saved: 'Сохранено',
    sendError: 'Ошибка отправки',
    addNewLoad: '+ Добавить / Распознать груз',
    parseWithAi: 'Анализировать с AI',
    parsing: 'Анализируем...',
    sampleBrokerEmail: 'Вставить пример email брокера',
    inputMethod: 'Метод ввода',
    inputPaste: 'Текст / Email',
    inputOcr: 'Скриншот OCR',
    inputVoice: 'Голосовая заметка',
    sourceSpansTitle: 'Цитаты из исходного текста',
    counterOffer: 'Встречное предложение',
    acceptOffer: 'Принять ставку',
    brokerVerification: 'Проверка брокера в FMCSA',
    safetyRating: 'Рейтинг безопасности',
    bondStatus: 'BMC-84 Бонд ($75k)',
    doubleBrokerRisk: 'Риск дабл-брокеринга',
    tollsEst: 'Платные дороги (оценка)',
    grossRpm: 'Валовая ставка (Gross RPM)',
    historicAvg: 'Среднее за 90 дней',
    driverActions: 'Быстрые действия водителя (Telegram)',
    driverSendStatus: 'Отправить статус',
    driverAccepted: 'Принял груз',
    driverLoaded: 'Загрузился (BOL)',
    driverInTransit: 'В пути',
    driverArrived: 'Прибыл на выгрузку',
    driverDelivered: 'Выгрузился (POD)',
    driverIssue: 'Проблема / Опоздание',
    uploadDoc: 'Загрузить фото документа',
    brokerUpdateDraft: 'Check-Call для брокера',
    copyUpdate: 'Копировать',
    copied: 'Скопировано ✔',
    shiftReportTitle: 'Отчет смены (17:00–03:00)',
    exportReport: 'Экспорт отчета (TXT / PDF)',
    close: 'Закрыть',
  },
  en: {
    appName: 'LGS Dispatch',
    tagline: 'US Trucking AI Dispatch Copilot for BPO Teams',
    search: 'Search',
    searchPlaceholder: 'Load, broker, lane, MC#...',
    shift: 'Shift 17:00–03:00 (EST)',
    client: 'Client Carrier',
    selectCarrier: 'Select Carrier',
    inbox: 'INCOMING LOADS',
    loadCard: 'LOAD COPILOT',
    driverPanel: 'DRIVER & FLEET',
    trust: 'AI Confidence',
    pickup: 'Pickup',
    delivery: 'Delivery',
    brokerOffer: 'Broker Offer',
    perMile: 'per mile',
    profitCalc: 'Profit & Lane Calculator',
    deadhead: 'Deadhead',
    fuel: 'Fuel Expense',
    netEst: 'Estimated Net',
    rpm: 'Net RPM',
    low: 'low rate',
    brokerCheck: 'FMCSA Broker Verification',
    mcActive: 'MC Authority Active',
    draftEn: 'Broker Response Draft (EN)',
    edit: 'Edit',
    approveSend: 'Approve & Send',
    approved: 'Sent ✔',
    assignLoad: 'Assign to Driver',
    assigned: 'Assigned',
    connected: 'connected',
    lastStatus: 'Last Status',
    minAgo: 'min ago',
    noDriver: 'No driver assigned',
    supervisor: 'Supervisor Console',
    dispatcherDesk: 'Dispatcher Desk',
    today: 'Today',
    activeLoads: 'Active Loads',
    delayed: 'Delayed / Problem',
    unanswered: 'Unanswered (>30 min)',
    redBroker: 'High Risk Brokers',
    dispatcherCol: 'Dispatcher',
    loadsCol: 'Loads',
    avgReply: 'Avg Reply Time',
    approvalRate: 'AI Draft Approval Rate',
    flags: 'Flags',
    flagSlowReply: 'Slow Reply',
    flagHighEdit: 'High Edit Rate',
    reportPdf: 'Export Shift Report',
    min: 'min',
    none: '—',
    status: {
      new: 'New',
      negotiating: 'Negotiating',
      assigned: 'Assigned',
      in_transit: 'In Transit',
      delivered: 'Delivered',
      problem: 'Problem',
    },
    risk: {
      green: 'Verified (FMCSA OK)',
      yellow: 'Caution (New Authority)',
      red: 'High Risk (Bond Inactive / Scam)',
    },
    equipment: {
      dry_van: '53\' Dry Van',
      reefer: '53\' Reefer',
      flatbed: 'Flatbed',
      step_deck: 'Step Deck',
      power_only: 'Power Only',
      box_truck: 'Box Truck',
      cargo_van: 'Cargo Van',
      other: 'Other',
    },
    langName: 'English',
    lowConfidence: 'Low Confidence — Dispatcher verification required',
    needsReview: 'Needs Review',
    source: 'Source Message',
    profit: 'Profit',
    miles: 'miles',
    saved: 'Saved',
    sendError: 'Error sending',
    addNewLoad: '+ Ingest / New Load Message',
    parseWithAi: 'Extract with AI Copilot',
    parsing: 'Extracting fields...',
    sampleBrokerEmail: 'Paste Sample Broker Email',
    inputMethod: 'Input Channel',
    inputPaste: 'Paste Text / Email',
    inputOcr: 'OCR Screenshot',
    inputVoice: 'Voice Transcript',
    sourceSpansTitle: 'Extracted Source Spans',
    counterOffer: 'Counter-Offer',
    acceptOffer: 'Accept Offer',
    brokerVerification: 'FMCSA Broker Verification',
    safetyRating: 'Safety Rating',
    bondStatus: 'BMC-84 Surety Bond',
    doubleBrokerRisk: 'Double-Brokering Risk',
    tollsEst: 'Estimated Tolls',
    grossRpm: 'Gross RPM',
    historicAvg: '90-Day Lane Average',
    driverActions: 'Driver Quick Actions (Telegram)',
    driverSendStatus: 'Post Status Update',
    driverAccepted: 'Accepted Load',
    driverLoaded: 'Loaded (BOL Photo)',
    driverInTransit: 'In Transit',
    driverArrived: 'Arrived at Receiver',
    driverDelivered: 'Delivered (POD)',
    driverIssue: 'Report Issue / Delay',
    uploadDoc: 'Upload Document Photo',
    brokerUpdateDraft: 'Broker Check-Call Update',
    copyUpdate: 'Copy Update',
    copied: 'Copied ✔',
    shiftReportTitle: 'Shift Operations Report (17:00–03:00)',
    exportReport: 'Export Report (TXT / Print)',
    close: 'Close',
  },
};

export const LANGS: { code: Lang; label: string }[] = [
  { code: 'uz', label: 'UZ' },
  { code: 'ru', label: 'RU' },
  { code: 'en', label: 'EN' },
];

export const translations = dict;
