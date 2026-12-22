# Баталгаа

Шийдгүй (unsatisfiable) гэсэн нотолгоог шалгадаг, өөрөө зөв гэдэг нь батлагдсан шалгагч.

SAT шийдэгч "шийдтэй" гэж хариулбал олсон шийдийг нь хэн ч амархан шалгаж чадна. Харин "шийдгүй" гэсэн хариуд итгэхэд
хэцүү: шийдэгчид бол том, маш их оновчилсон програмууд тул хааяа алдаа гаргадаг. Тиймээс шийдэгч LRAT форматаар нотолгоо
бичиж, жижиг шалгагч түүнийг уншина. Гэхдээ тэр шалгагч өөрөө зөв байх ёстой. Энэ төсөл бол Anthropic-ийн
[AnTT](https://github.com/anthropics/rattle/tree/main/antt) нотолгооны системээр бичсэн LRAT шалгагч бөгөөд "шалгагч
зөвшөөрсөн бол томьёо үнэхээр шийдгүй" гэсэн теоремыг мөн батална.

```console
$ ./batalgaa.py tests/data/pigeonhole6.cnf tests/data/pigeonhole6.cadical.lrat
s VERIFIED UNSATISFIABLE
$ ./batalgaa.py tests/data/satisfiable.cnf tests/data/satisfiable.forged
s NOT VERIFIED: the line that adds clause 40 is wrong
```

Хоёр дахь жишээ нь шийдтэй томьёо, хуурамч нотолгоо хоёр. Батлагдаагүй, C хэлээр бичсэн `lrat-check` шалгагч үүнийг
зөв гэж хүлээн авдаг.

## Юу батлагдсан бэ

```agda
verify_sound : (cnf proof : String) → verify cnf proof ≡ verified → UnsatText cnf
```

`verify` хоёр текстийг зөвшөөрсөн бол эхнийх нь ямар нэг f томьёоны DIMACS файл мөн бөгөөд f-ийг үнэн болгох утгын
оноолт байхгүй. Нөхөөгүй цоорхой ч, нэмсэн аксиом ч байхгүй.

## Ажиллуулах

```sh
scripts/setup.sh                              # AnTT-г татаж бүтээнэ: ойролцоогоор 9 GiB санах ой, 20 гаруй минут
./batalgaa.py formula.cnf proof.lrat          # төлөв: 0 батлагдсан, 1 үгүй, 2 буруу дуудсан, 3 хязгаарт хүрсэн
python3 -m unittest discover -s tests -v
```

## Юунд итгэх шаардлагатай вэ

- тодорхойлолтууд: `Spec.antt`, DIMACS уншигч `parse`, теоремын өгүүлбэр;
- хоёр файлыг AnTT-ийн модульд өөрчлөлгүй хуулдаг `batalgaa.py`;
- AnTT өөрөө (цөм, боловсруулагч, дотоод тоо ба тэмдэгт мөр) болон Rust.

Шийдэгч, шалгагчийн код, LRAT уншигчид итгэх шаардлагагүй.

## Хязгаарлалт

Том нотолгоонд санах ой хүрэлцэхгүй, учир нь AnTT тооцооллын явцад санах ойгоо чөлөөлдөггүй. Хэмжилтийг
[docs/benchmarks.md](docs/benchmarks.md)-ээс, дэлгэрэнгүйг [README.md](README.md)-ээс, AnTT-тэй ажилласан тэмдэглэлийг
[docs/experience.md](docs/experience.md)-ээс үзнэ үү. Код нь MIT лицензтэй.
