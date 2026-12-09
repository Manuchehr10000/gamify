// The admin's «Coins and market» switch, off by default: off, guests see points only and no way to the market.
// The feed and the profile carry it; the last one seen stays on the phone, so a task page, a quiz or /market opened
// straight away goes by it too. With storage blocked (private mode) it lasts until the page reloads.
const KEY = 'coins_market'

function read(): boolean {
  try {
    return localStorage.getItem(KEY) === '1'
  } catch {
    return false
  }
}

let on = read()

export const coinsShown = (): boolean => on

export function showCoins(value: boolean) {
  on = value
  try {
    localStorage.setItem(KEY, value ? '1' : '0')
  } catch {
    // kept for this page only
  }
}
