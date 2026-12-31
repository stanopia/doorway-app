// The street behind the log-in form.
import { furniture, shop } from './street.js';

const SHOPS = [['Calloway Bakery', 'Bakery', 5, 4], ['Bluebird Dental', 'Dentist', 3, 1], ['Harbor Lane Florist', 'Florist', 3, 5],
  ['Lantern Books', 'Books', 2, 2], ['Ortega Roofing', 'Roofing', 4, 4], ["Tilda's Tailoring", 'Tailor', 2, 3], ['Juniper Yoga', 'Yoga', 1, 0],
  ['Grand Hardware', 'Hardware', 5, 5], ['Peppertree Vet', 'Vet', 4, 1], ['Kestrel Auto', 'Auto repair', 3, 3]];
document.getElementById('street').innerHTML = SHOPS.map(([name, trade, established, outdated], i) => furniture(i)
  + `<span class="shop">${shop({ name, trade, established, outdated, state: 'checked', verdict: '', visits: [] })}</span>`).join('');
