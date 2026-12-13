// „Tell a friend”: tekst z linkami do obu sklepów i jednorazowa propozycja po 3. zapisanej karcie.
import { APP_STORE_URL, PLAY_URL, inviteContent, shouldOfferInvite } from '../../src/invite';
import { done, eq, ok } from './_h';

const ios = inviteContent('ios').message;
const and = inviteContent('android').message;
ok('ios: both store links', ios.includes(APP_STORE_URL) && ios.includes(PLAY_URL), ios);
ok('android: both store links', and.includes(APP_STORE_URL) && and.includes(PLAY_URL), and);
ok('ios: iPhone link first', ios.indexOf(APP_STORE_URL) < ios.indexOf(PLAY_URL));
ok('android: Android link first', and.indexOf(PLAY_URL) < and.indexOf(APP_STORE_URL));
ok('english only, no Polish letters', !/[ąćęłńóśźż]/i.test(ios + and));

eq('offer on 3rd save', shouldOfferInvite(2, 3, false), true);
eq('no offer on 2nd save', shouldOfferInvite(1, 2, false), false);
eq('no offer twice', shouldOfferInvite(2, 3, true), false);
eq('no offer when removing', shouldOfferInvite(3, 2, false), false);
eq('no offer on 4th save', shouldOfferInvite(3, 4, false), false);
done('invite');
