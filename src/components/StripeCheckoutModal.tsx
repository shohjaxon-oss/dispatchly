import { useState } from 'react';
import { ArrowLeft, CreditCard, Lock } from 'lucide-react';
import { NumeoLogo } from './NumeoLogo';

interface Props {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (plan: string) => void;
}

export function StripeCheckoutModal({ isOpen, onClose, onSuccess }: Props) {
  const [currency, setCurrency] = useState<'UZS' | 'USD'>('UZS');
  const [email, setEmail] = useState('iamshokhjaxon@gmail.com');
  const [cardNumber, setCardNumber] = useState('4242 •••• •••• 4242');
  const [expDate, setExpDate] = useState('12/28');
  const [cvc, setCvc] = useState('389');
  const [cardName, setCardName] = useState('Shokhjaxon Ravshanov');
  const [country, setCountry] = useState('Uzbekistan');
  const [processing, setProcessing] = useState(false);
  const [success, setSuccess] = useState(false);

  if (!isOpen) return null;

  const priceFormatted = currency === 'UZS' ? 'UZS 4,489,919.50' : '$359.88';

  const handleSubscribe = (e: React.FormEvent) => {
    e.preventDefault();
    setProcessing(true);
    setTimeout(() => {
      setProcessing(false);
      setSuccess(true);
      setTimeout(() => {
        onSuccess('Ultra');
        onClose();
        setSuccess(false);
      }, 1200);
    }, 1000);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs p-4 overflow-y-auto select-none">
      <div className="w-full max-w-4xl rounded-3xl bg-white shadow-2xl border border-slate-200 overflow-hidden flex flex-col md:flex-row my-auto">
        {/* Left Column: Plan Summary (Matches Image 8 Left) */}
        <div className="w-full md:w-5/12 bg-slate-50/70 p-8 border-r border-slate-200/90 flex flex-col justify-between space-y-6">
          <div className="space-y-6">
            <button
              onClick={onClose}
              className="flex items-center gap-2 text-xs font-semibold text-slate-500 hover:text-slate-900 transition-colors"
            >
              <ArrowLeft size={14} />
              <NumeoLogo size="sm" />
            </button>

            <div>
              <span className="text-xs text-slate-400 font-medium">Subscribe to Ultra</span>
              <h2 className="text-2xl font-extrabold text-slate-900 mt-0.5 font-normal">
                {priceFormatted}
                <span className="text-xs font-normal text-slate-500 ml-1">per year</span>
              </h2>
            </div>

            {/* Currency Switcher: UZS vs USD (Image 8) */}
            <div className="grid grid-cols-2 gap-2 bg-slate-200/70 p-1 rounded-xl text-xs font-bold">
              <button
                type="button"
                onClick={() => setCurrency('UZS')}
                className={`flex items-center justify-center gap-1.5 py-1.5 rounded-lg transition-all ${currency === 'UZS'
                    ? 'bg-white text-slate-900 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                  }`}
              >
                <span>🇺🇿</span>
                <span>UZS</span>
              </button>
              <button
                type="button"
                onClick={() => setCurrency('USD')}
                className={`flex items-center justify-center gap-1.5 py-1.5 rounded-lg transition-all ${currency === 'USD'
                    ? 'bg-white text-slate-900 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                  }`}
              >
                <span>🇺🇸</span>
                <span>USD</span>
              </button>
            </div>

            {currency === 'UZS' && (
              <p className="text-[10px] text-slate-400 leading-tight">
                1 USD = 12,476.1549 UZS. Charges will vary based on exchange rates.
              </p>
            )}

            <div className="pt-4 border-t border-slate-200 space-y-1">
              <div className="flex items-center justify-between text-xs font-bold text-slate-800">
                <span>Ultra</span>
                <span className="font-normal">{priceFormatted}</span>
              </div>
              <p className="text-[11px] text-slate-500 leading-relaxed">
                All Numeo Spot Pro features plus AI hub + Load hub
              </p>
              <p className="text-[10px] text-slate-400 font-medium pt-0.5">
                Billed annually
              </p>
            </div>
          </div>

          <div className="text-[11px] text-slate-400 flex items-center gap-1.5">
            <Lock size={12} className="text-emerald-600" />
            <span>256-bit SSL encrypted checkout</span>
          </div>
        </div>

        {/* Right Column: Stripe Payment Form (Matches Image 8 Right) */}
        <div className="w-full md:w-7/12 p-8 space-y-5 bg-white flex flex-col justify-between">
          <form onSubmit={handleSubscribe} className="space-y-4 text-xs">
            {/* Express Checkout Options: Apple Pay & Link */}
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                className="py-2.5 rounded-xl bg-black text-white font-bold flex items-center justify-center gap-1.5 hover:bg-slate-900 shadow-xs"
              >
                <span> Pay</span>
              </button>
              <button
                type="button"
                className="py-2.5 rounded-xl bg-[#00D924] text-white font-extrabold flex items-center justify-center gap-1 hover:bg-[#00B81E] shadow-xs"
              >
                <span>❯ link</span>
              </button>
            </div>

            {/* OR Divider */}
            <div className="relative my-2 flex items-center justify-center">
              <div className="w-full border-t border-slate-200" />
              <span className="absolute bg-white px-3 text-[10px] font-bold text-slate-400 uppercase">
                OR
              </span>
            </div>

            {/* Contact info */}
            <div>
              <label className="text-[11px] font-semibold text-slate-600 block mb-1">
                Contact information
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-900 outline-none focus:border-blue-600 focus:bg-white"
              />
            </div>

            {/* Payment Method */}
            <div className="space-y-2">
              <label className="text-[11px] font-semibold text-slate-600 block">
                Payment method
              </label>

              <div className="rounded-xl border border-slate-200 bg-white p-3 space-y-2.5">
                <div className="flex items-center justify-between border-b border-slate-100 pb-2">
                  <div className="flex items-center gap-2 font-bold text-slate-800">
                    <CreditCard size={14} className="text-blue-600" />
                    <span>Card</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <span className="text-[9px] font-bold bg-blue-100 text-blue-800 px-1 py-0.5 rounded">VISA</span>
                    <span className="text-[9px] font-bold bg-amber-100 text-amber-800 px-1 py-0.5 rounded">MC</span>
                  </div>
                </div>

                <div>
                  <label className="text-[10px] text-slate-400 block mb-0.5">Card number</label>
                  <input
                    type="text"
                    value={cardNumber}
                    onChange={(e) => setCardNumber(e.target.value)}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs font-normal outline-none"
                  />
                </div>

                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="text-[10px] text-slate-400 block mb-0.5">MM / YY</label>
                    <input
                      type="text"
                      value={expDate}
                      onChange={(e) => setExpDate(e.target.value)}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs font-normal outline-none"
                    />
                  </div>
                  <div>
                    <label className="text-[10px] text-slate-400 block mb-0.5">Security code</label>
                    <input
                      type="text"
                      value={cvc}
                      onChange={(e) => setCvc(e.target.value)}
                      className="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs font-normal outline-none"
                    />
                  </div>
                </div>

                <div>
                  <label className="text-[10px] text-slate-400 block mb-0.5">Name on card</label>
                  <input
                    type="text"
                    value={cardName}
                    onChange={(e) => setCardName(e.target.value)}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs outline-none"
                  />
                </div>

                <div>
                  <label className="text-[10px] text-slate-400 block mb-0.5">Billing information</label>
                  <select
                    value={country}
                    onChange={(e) => setCountry(e.target.value)}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2 text-xs outline-none"
                  >
                    <option>Uzbekistan</option>
                    <option>United States</option>
                    <option>Kazakhstan</option>
                    <option>United Kingdom</option>
                  </select>
                </div>
              </div>
            </div>

            <label className="flex items-center gap-2 cursor-pointer text-[11px] text-slate-600">
              <input type="checkbox" defaultChecked className="rounded text-blue-600 focus:ring-0" />
              <span>Save my information for faster checkout</span>
            </label>

            {/* Subscribe Button */}
            <button
              type="submit"
              disabled={processing || success}
              className="w-full py-3 rounded-xl bg-[#1D68FE] hover:bg-[#1554D1] text-white font-bold text-xs shadow-md transition-colors disabled:opacity-50"
            >
              {success ? '✔ Payment Successful! Upgrading...' : processing ? 'Processing with Stripe...' : 'Subscribe'}
            </button>
          </form>

          {/* Footer */}
          <div className="pt-2 text-center text-[10px] text-slate-400 space-x-2">
            <span>Powered by <strong>stripe</strong></span>
            <span>·</span>
            <a href="#" className="hover:underline">Terms</a>
            <span>·</span>
            <a href="#" className="hover:underline">Privacy</a>
          </div>
        </div>
      </div>
    </div>
  );
}
