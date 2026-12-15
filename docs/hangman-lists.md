# HANGMAN's word lists

[HANGMAN](../games/HANGMAN.TXT) hides its words in one string in the program: each letter shifted, the words chained
(see *Hidden, chained words in a string* in [idioms.md](idioms.md)). Swap in another string, and change one number,
and it plays with other words. Here are a dozen lists to choose from, and how to make your own.

The words aren't printed here, so you can play a list fresh. To see what a list holds, run
`python3 hangman.py --show STRING` in `B8Script-interpreters/testing/`.

## Putting a list in

1. Open `games/HANGMAN.B8S` in a text editor. It is one line.
2. Find the long string just before `"l!`. It starts like this: `;0)0)0)]0r!"74038=6A0E8CH>D=64A45A4B...`
3. Replace everything between its quotes with a string from below. Copy it exactly: it is easy to lose a
   character such as `;` or `<`.
4. Find `100R6*` (it comes soon after) and change `100` to the list's number of words, shown beside it. That is how
   many words the game picks from.
5. Save it under a new name, such as `HANGFOOD.B8S`, so the original stays as it is, and run it with any runner. In
   the [web player](../web/b8script.html), paste the edited line into the program box and run it.

`HANGMAN.TXT`, the commented source, has the same string and the same `100R`, if you would rather edit that and strip
it with `b8strip.py`. The repository's own tests expect the shipped list, so keep a new list in your own copy.

## Themed lists

**Space** (22 words: use `22R`)

```text
>A18C0;D=0C82A0C4ABC4;;0A>C0C4B0CDA=B7DCC;42;8?B4;;8?B4C4A=0;0=38=60B4>DBC0A;8CA02:4A0380=CA0=B8C4;BC0A>C0C>A>2:4CBC0C8>=4?CD=4@D8=>G
```

**Computers** (30 words: use `30R`)

```text
8=34G4342>34A45A4B74034ABD1=4CBC0ACD?A>24BBC>A064=2>34A4@D4BC>66;4B46<4=CA02:4A4CDA=B?>>;4A41>>CB42C>AB4AE4ABCA40<BC02:434B:C>?A>6A0<>3D;4B>2:4CBCA8=6B20==4AD=C8<4<D;0C4G42DC4=2AH?C
```

**Radio** (30 words: use `30R`)

```text
?A40<?B86=0;B?0A:43D<<84BC0C8>=4CF>A:4H;8=4<8CC4342>34A06274F40C74A4;0H438?>;4B@D4;27403B4CA05582>=C4BCD=8=6B?40:4A4?40CBF44?4A>C0C>A0380C4<8CC4A4248E4=2>34A0380;B:8??43868C0;>038=6
```

**Animals** (26 words: use `26R`)

```text
1D550;>BCA8274AA8=68A0554A<8=4B4A?4=C0A?>=B?834AB406D;;>1BC4A0CC;4A0118CBF0;;>F8;320C86A4BBD=58B70<BC4A>>BC4A022>>=0AF70;4>?0A3>=:4HB?0AA>F78??4C>D20=B0A38=4
```

**Food** (30 words: use `30R`)

```text
6A0=>;0?A82>CDA:4HB>H140=>>3;4B20;;>?40=DCBD=304B055A>=D664CB?8=027033>2:4C27D?82:;4B?A>DCB74A14CDA=8?B0A38=4=CA44BC4F?>C0<0;4B7A8<?B0DB06430<0<42;08ABCAD34;0B06=0E>203><4;4CB0;0<8B
```

**Winter** (25 words: use `25R`)

```text
2>CC06466=>6B?AD24B78E4AB;4867B=>F8=6>66;4B;DB74BD=B4CB20AE4B:0C4AB=>F<4=DC<46B;4364BC0A;8CD=3A0B:8F40A811>=B=>F20CF8=:;4E4=8=68=64AB:0C8=6;8BC4=867C;H
```

**Music** (18 words: use `18R`)

```text
<DB820;D;;01H>34;4A7HC7<B8=64ABCA8=6BC0=I0B>=0C0B>;>8BC4<?4BCAD<?4C0<1>DA06C8<4=2>A4B8=68=6D8C0AB>?A0=>2C0E4B
```

**Garden** (17 words: use `17R`)

```text
C>?B>8;405;4CA44C>?;0=C4A>B41D307;80B40B>=B7>E4;B?A>DCB7AD11H0AA>FB44314308B84B0?;8=60A34=B?8=027>;;84B
```

## Mixed lists

A hundred common words each, the same size as the shipped list, so `100R` stays as it is.

**Mixed 1**

```text
B>;384A022>>=D2;4DBCA4C27H3A0=CDA18=4G?A4BB20;;>?;0BC82744C07>DB8=6>A8;;0;<0=02;0BB820B2034;0BC824A0<82>>:84B4A?4=C>A=03>2C06>=48C74A>>5C>?A>24BB74;C4A45A4B70<<>2:4C27D?0A034B7>F4ABD224BBF40C4A4?;820=8<0;B:H;8=4=3;4BB74A855>BB8;B8;4=24G7818CBD=0<8=3>>ABC038D<06=4CB24=4AH>D=64A7D10A1;>BB><0A1;4B4AE0=CDA=8?BD=140<0=B8>=4CF>A:8CC4=B27>;0A08=1>F0;=DCB2>>C4A45;42C82:4CB4CC8=6>=3>;02CA4BBD??>ACAD<?4C7>D67C>DA8B<403>FB?>=B>A4;40B4@D0C>A>>BC4A4B?42C4<?4BCA08=4A4E4=D4?8B>34GC8=2C74A<0;8<8C434B:C>?0?A8:0=G8>DB>?A0=>1B2DA4G0<?;4<4A0;3H=0<82;DBC4A4@D4BCA0=B8CF8BC4A4038=64=4A0;>1BC4A4E4AB4E4=8=6;0284A>DC8=4
```

**Mixed 2**

```text
F8=C4ABD=A8B4;0BC824A0<828A2D8CDA=8?BD224BB20;;>?;0BC82D;CDA4<1A024=3;4BB7>F4AB74;C4A4;40B4G?A4BBF40C4A>>5C>?090<0B78<<4A>>BC4A4?;820;<0=02;0BB82;>C74B74A855>D=34A7D10A10A608=>C78=6>=3>;033A4BBD1942C82:4CBC038D<06=4CB4A?4=CAD<?4CA0?4I4@D0C>A45;42C74A<0;40C74A4CA40C>DA8B<403>FBD=140<0A1;4B?>=B>A08=1>F055;4B;8??4A4@D4BC4<?4BC4GCDA4;4<4=CA08=4A42H2;4<4A0;3A4BB4A4248?CH?820;867C4A0380=C>A=03>A60=82>>:84B?8=027>DB8=6>A8;;0=G8>DB>?A0=>1E8>DBC><0274A>8=4?8B>34GC8=2C40274A>DC8=40BC4A=4CF>A:4C27D?A>24BBF0;;>F40C74A45A4B7D=3A434B:C>?0A034B4CC8=6;0284A4038=6;8<<4A4B>;E4;4E0C438C8>=DAB4AH>D=64A4<=0=CA8D<?7
```

**Mixed 3**

```text
BD=A8B4;0BC82;0BB824A0<82><?0BB7>F4ABC><027H3A0=C4AA02438C8>=D2;4DB20;;>?0H<4=C82:4CBD224BB78<<4A>>5C>?;0BC82;>C74B74;C4A4;40B4=3;4BB27>;0A4?;820;<0=02DBC0A34B:C>?0C84=CDA=8?BD=140<0A1;4B?>=B>A4B?42CH?820;0=C4A=48C74A7D10A1A>C74A>>BC4A4<=0=C>DA8B<06=4CB74A855>BB8;BC038D<403>FB4BB8>=>C01;4G?A4BB;8??4A45;42CA0=B8CAD<?4CA08=4A08=1>F8C=4BB:H;8=4;4E0C4;4<4=C40274A4E4=D4?8B>34E4=8=6>A8;;0=>C74A4E4AB4@D0C>A0380=CA8D<?7>DB8=6>=3>;033A4BB?4280;8<8C43H=0<82>>:84BF0;;>F40C74A45A4B70AE4BC>A=03>55824A4@D4BC4GCDA4<4A0;380<>=3A0F8=6;8<<4A4038=64=D8=4A>B8>=4DCA0;867C4A4CA40C7>D67CA0?4I4=CA0=CBD=0<8=3>>AB>?A0=>
```

**Mixed 4**

```text
=4CF>A:4C27D?0A034BD?A4<4<4A0;3H=0<82;0BB824A0<82;>C74B7>F4ABD224BB20;;>?A>1;4<06=4CB?8=0270AE4BC82:4CB4CC8=6>A8;;0F:F0A34BB4ACDA=8?B>;384A>>5C>?;0BC82>>:84B?>=B>A4?;820;<0=02A02:4A>>BC4A022>>=D2;4DBCD34=CA0=B8CA08=4A4@D4BCF8BC4A7D10A1;>BB><0A1;4B74A855>BB8;B4BB8>=>C01;4G0<?;4;0BC82><?0BB8=24A4=3;4BBC038D<403>FB74;C4A08=1>F4;2><4G?A4BBF0;;>F8C=4BBD=140<>=0A27018C0C740C4A4CA40CBD=0<8<?A4BBF40C4A4B?42C>DA8B<8=8<D<>=BC4A4<=0=C>A=03>?C820;867C4A4;40B4E4=8=6>=3>;02CA4BB>?A0=>A60=82>=24AC40274A>DC8=4A>B8>=48C74A4038=6A0=8C4GC8=2CA8D<?7D=3A43>;?78=>C78=6>DA<4CH?820;42CDA4?8B>34<1A024;4<4=C7D=34A45;42C
```

## Making your own

`B8Script-interpreters/testing/hangman.py` does the work:

- `python3 hangman.py --make WORD ...` turns chained 7-letter words of your own into the string, says the number to
  put in place of `100`, and refuses words that aren't chained or aren't 7 lower-case letters.
- `python3 hangman.py --mixed N` makes a string of N chained words from `hangman.txt`, its list of 471 common
  7-letter words. Give a seed after N for the same list again.
- `python3 hangman.py --show STRING` lists the words in a string.

The rules, if you make one by hand:

1. **Seven letters a word, lower case only.** A capital or anything else outside a to z can turn into a quote or a
   slash and break the program.
2. **Chained:** each word starts with the last letter of the one before. No word twice.
3. **One run of letters,** dropping the first letter of every word after the first: *heading gravity* becomes
   `headingravity`. Word n starts at letter 6n.
4. **Shift each letter down by 49:** a to z become `0` to `9`, then `: ; < = > ? @`, then `A` to `I` (a is `0`, j is
   `9`, k is `:`, q is `@`, r is `A`, z is `I`).
5. **At most 255 words,** since the game picks one with a byte.
