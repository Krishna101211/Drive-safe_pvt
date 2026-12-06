import { describe, expect, it } from 'vitest';
import { nameKeys, toLatin } from './contacts';

describe('the person the rider names is searched in the whole address book', () => {
  it.each([
    ['विशाल', 'vishal'], ['राहुल', 'rahul'], ['कैवल्य', 'kaivaly'], ['आई', 'ai'],
  ])('%s -> %s (rough English letters, enough to search)', (dev, latin) => {
    expect(toLatin(dev)).toBe(latin);
  });

  it.each([
    ['विशाल सरला फोन लाव', ['vis']],
    ['Vishal sir ko call karo', ['vis']],
    ['कैवल्य ला मेसेज पाठव', ['kai']],
    ['राहुलला कॉल कर', ['rah']],
    ['maps kholo', ['map']],
    ['call karo', []],
  ])('"%s" -> %j', (said, keys) => {
    expect(nameKeys(said)).toEqual(keys);
  });
});
