# WORDY's word lists

[WORDY](../games/tweet280/WORDY.TXT) (a tweet game, see [tweets.md](tweets.md#wordy)) hides its 16 words in one string of 65 characters. Swap in another string and it plays with another set of words. Here are some to choose from, and how to make your own.

## Putting a list in

1. Open `games/tweet280/WORDY.B8S` in a text editor. It is one line.
2. Find the string just after `[Sj@w@+,49+]`: the 65 characters between the quote there and the next quote, which is followed by `l!`. It looks like this:

   ```text
   [Pj@s@+][Sj@w@+,49+]"278;3A4BB2AD1;>F=4AE4@D0;D2:H>D=6A>E4G8BCA0B70E4=4E4A8E4A038>D67C"l!"/{WORDY"$...
                        └───────────────── replace these 65 characters ─────────────────┘
   ```

3. Replace those 65 characters with a string from a table below, keeping the quotes. Copy it exactly: it is easy to lose a character such as `;` or `<`. The game stays 277 characters.
4. Save it under a new name, such as `WORDYSPC.B8S`, so the original stays as it is, and run it with any runner. In the [web player](../web/b8script.html), paste the edited line into the program box and run it.

`WORDY.TXT`, the commented source, has the same string on a line of its own, `"..."l!`, if you would rather edit that and strip it with `b8strip.py`.

The repository's own tests expect the shipped list (one checks a loss against the word "dress"), so keep a new list in your own copy rather than in `WORDY.B8S` itself.

## Themed lists

The answers are in the right-hand column, so look away if you want to play that list fresh.

| Theme | String | Its words (spoilers) |
|---|---|---|
| Space | `34;C0C;0BC0AB>;0A03>=867C834BD8CB:84B86<0;?70BCA>I>=40AC74;8G4=>=` | delta atlas stars solar radon night tides suits skies sigma alpha astro ozone earth helix xenon |
| Computers | `FA8C4A0B4364B2>A4=C4A403B74;;014;>682><<0334A4B4C>:4=>34B>ACBC02:` | write erase edges score enter reads shell label logic comma adder reset token nodes sorts stack |
| Radio | `4;<4A>64A0C43D<<H0A3B?0A:=>1BF44?;0C4C74A0=64<8CB?>CB:43B4=3B:8?B` | elmer roger rated dummy yards spark knobs sweep plate ether range emits spots skeds sends skips |
| Animals | `2A01B=08;;0<0334A0E4=4FCB=0:46A4C>03B7A4F70;406;4;0=38=6>CC4A>18=` | crabs snail llama adder raven newts snake egret toads shrew whale eagle eland dingo otter robin |
| Food | `;4<>=027>=8>=DCCH40BC02>BHAD?40ABF44CA40C0ACBD60A>0BC>0BCA>DC7H<4` | lemon nacho onion nutty yeast tacos syrup pears sweet treat tarts sugar roast toast trout thyme |
| Winter | `B>2:BC0AB=>FH0A3B;44CA44B;>?4<14A8364;E4B;43B20A5;D55A>BCA40C>0BC` | socks stars snowy yards sleet trees slope ember ridge elves sleds scarf fluff frost treat toast |

## Mixed lists

Random sets of common words, made by `wordy.py`. List the words of any of them with `wordy.py --show STRING`.

```text
F>D=30=240A;H027CA08C7A>F834=8424G02C>0BC0BC4E4AH84;3>D67D<83>=DC
D=34A>0BCA0<?>;0A8?4=>8B4;34A08=H027CA08CADBC>G82;8=6A8=3A0=:=02:
A40270C2740EH40BC0?8A40;<8=>A414;0B4A>2:H>D=6A>F=>C27D<0=4E4A8E4A
CADBCA814AA>A8364E4AH84;3>8=6A>0=4E4A8683A05C>=82>D2740EH>DC7>D=3
?;D<1A40:>0;0??;4<?CH>DC7>D=3>I4=>1;4GCA0;8:4;8C40C4=>C2740EH>D=6
```

## Making your own

`B8Script-interpreters/testing/wordy.py` does the work:

- `python3 wordy.py --make WORD ...` turns 16 chained words of your own into the string, and refuses words that aren't chained or aren't 5 lower-case letters.
- `python3 wordy.py 5` prints five new mixed strings, from `wordy.txt`, its list of 895 common 5-letter words.
- `python3 wordy.py --show STRING` lists the words in a string, and refuses a string that couldn't have come from 16 such words.

To make a list by hand:

1. **Pick 16 words of 5 letters, chained:** each word starts with the last letter of the one before, as in *delta atlas stars solar*. No word twice.
2. **Lower case only.** A capital letter or anything else outside a to z can encode as a quote or a slash and break the program: a capital S, for one, becomes a quote.
3. **Write them as one run of letters,** dropping the first letter of every word after the first (it is the last letter of the word before): *delta atlas stars* becomes `deltatlastars`. Sixteen words make 65 letters, and word n begins at letter 4n.
4. **Shift each letter down by 49:**

   | a | b | c | d | e | f | g | h | i | j | k | l | m | n | o | p | q | r | s | t | u | v | w | x | y | z |
   |---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
   | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` | `8` | `9` | `:` | `;` | `<` | `=` | `>` | `?` | `@` | `A` | `B` | `C` | `D` | `E` | `F` | `G` | `H` | `I` |

   So *delta* is `34;C0`. Every character in a good string is in that table, so none is a quote or a slash.
5. **Check it** with `python3 wordy.py --show STRING`: it should list your 16 words.

A list needs exactly 16 words, because the game picks one with `16/%;` and finds it at `4*`. A longer list would need those numbers changed and more characters than a tweet has room for.
