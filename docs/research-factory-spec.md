# Yerel Bilimsel Araştırma Fabrikası (Local Scientific Research Factory) — Teknik Spesifikasyon

| Alan | Değer |
| :--- | :--- |
| **Belge Kimliği** | `SPEC-SRF-001` |
| **Sürüm** | `0.1.0-locked` |
| **Durum** | Onaylandı (v0.1 Uygulama Aşamasında) |
| **Monorepo Kökü** | `/Users/azizcetin/Desktop/Research Factory` |
| **Temel Teknoloji Yığını** | Workflun `v0.0.9` (`/Users/azizcetin/.local/bin/workflun`) + Antigravity CLI (`agy`) + Yerel/SLURM/Colab GPU (`colab-grab` / `colab-attach`) |
| **Maliyet Modeli** | Sıfır ek platform/SaaS maliyeti (yalnızca mevcut `agy` kotası + açık kaynak araçlar + mevcut yerel/HPC/Colab kaynakları) |
| **Yönetişim İlkesi** | Spec-Driven, Local-First, Veri Egemenliği, İnsan Onay Kapılı (Human-Gated), Çekişmeli Doğrulama (Adversarial Audit) |

> [!NOTE]
> Bu spesifikasyondaki tüm Workflun komutları, şemaları, Antigravity eklenti/hook/workflow sözleşmeleri ve Colab GPU araçları, yerel sistemdeki gerçek kurulumlar incelenerek doğrulanmıştır (`workflun v0.0.9`, `agy` Customization & `run_workflow` belgeleri, `~/.local/bin/colab-grab`, `~/.local/bin/colab-attach`). Hiçbir hayali API varsayılmamıştır.

---

## 1. Problem, Vizyon ve Kapsam Dışı (Non-Goals)

### 1.1 Problem: Neden Standart Bir "Software Factory" Bilimsel Araştırma İçin Yetersizdir?

Warp Factories gibi yazılım odaklı ajan fabrikaları, iyi tanımlanmış gereksinimleri koda çevirmek ve deterministik birim testlerini (unit tests) yeşile döndürmek üzere tasarlanmıştır. Bilimsel araştırmada ise başarı ölçütü "kodun hatasız çalışması" değil, **epistemik geçerlilik, istatistiksel dürüstlük, tam tekrarlanabilirlik (reproducibility) ve veri sızıntısız (leakage-free) kanıt üretimidir**.

| Boyut | Standart Software Factory | Scientific Research Factory (Bu Spesifikasyon) |
| :--- | :--- | :--- |
| **Temel Belirsizlik** | Uygulama belirsizliği (gereksinim bellidir) | **Epistemik belirsizlik** (hipotez yanlış olabilir; doğru cevap "etki yok" olabilir) |
| **Başarı Kriteri** | Yeşil CI / geçen testler / merge edilen PR | **İstatistiksel & metodolojik geçerlilik** + kriptografik provenance + doğrulanmış metrik atıfları |
| **Başarısızlık / Negatif Sonuç** | Düzeltilmesi gereken bug | **Birinci sınıf bilimsel varlık** (`refuted`, `inconclusive`, `invalid` -> Lab Memory'ye kaydedilir) |
| **En Büyük Ajan Riski** | Hatalı kod veya regresyon | **Confirmation bias, p-hacking, validation leakage, ödül istismarı (reward hacking) ve uydurma sayılar** |
| **Çalıştırma Maliyeti** | Saniyeler süren ucuz testler | Dakikalar/saatler süren, faturalanan veya kuyruklanan **GPU/SLURM ağır hesaplama (heavy compute)** |
| **Değişmezlik (Immutability)** | Kaynak kod Git'tedir; test verisi sentetiktir | **`data/raw/` salt-okunur kutsal kaynaktır**; kod + konfigürasyon + veri hash'i + ortam birlikte kilitlenir |
| **Onay Mekanizması** | PR Review | **Fiziksel TTY tabanlı insan kapıları** (`workflun confirm`): hipotez pre-registration, bütçe ve bilimsel sonuç onayı |

### 1.2 Vizyon: Sıfır Ek Maliyetli, Veri Egemen, Workflun + Antigravity Fabrikası

Amacımız, harici SaaS fabrika platformlarına (Warp Factories vb.) bağımlı olmadan, tamamen kullanıcının kendi makinesinde (veya kurum içi VPC/HPC ortamında) çalışan modüler bir **Bilimsel Araştırma Fabrikası** kurmaktır:

1. **Sıfır Ek Platform Maliyeti:** Harici orkestrasyon abonelikleri, bulut ajan sunucuları veya ek veritabanı lisansları yoktur. Mevcut Antigravity (`agy`) kurulumu, açık kaynak `workflun` ikilisi, yerel Git/Git-LFS ve kullanıcının mevcut hesaplama kaynakları (macOS/Linux yerel, SLURM HPC, mevcut Colab GPU araçları) kullanılır.
2. **Yerel-Öncelikli (Local-First) ve Veri Egemenliği:** Ham araştırma verileri (`data/raw/`), ara çıktılar, deney defterleri (`research/`, `plan/`) ve laboratuvar hafızası (`lab-memory/`) yerel dosya sisteminde ve Git geçmişinde kalır. Üçüncü parti bulut orkestratörlerine ham veri yüklenmez.
3. **Mevcut Gerçek Yeteneklerin Üstüne İnşa (Don't Reinvent Workflun):** `workflun v0.0.9` halihazırda bilimsel araştırma kayıt defteri (`research/`), plan yaşam döngüsü (`plan/`), doğrulama seti koruması (`foundation` decision & tek seferlik `confirm` deciding run), kriptografik sayısal atıf doğrulaması (`workflun provenance value` + `workflun check`), izole worktree'ler (`workflun scratch --plan`) ve ajan-tarafından-taklit-edilemez TTY insan onayı (`workflun confirm`) sunar. Antigravity katmanı bunları yeniden yazmaz; **uzman çoklu-ajan orkestrasyonu, katı bağlam izolasyonu, çekişmeli bilimsel denetim, `PreToolUse` koruma kancaları, Colab GPU entegrasyonu ve proje-üstü Lab Memory** ile bunları eksiksiz bir fabrikaya dönüştürür.

### 1.3 Kapsam Dışı (Non-Goals)

- **Tam otonom "insansız bilim":** İnsan araştırmacı tasarım/bütçe onayı (Human Gate #1) ve bilimsel sonuç onayı (Human Gate #2) süreçlerinden çıkarılmaz.
- **Workflun çekirdeğini yeniden uygulamak:** Provenance grafı, kilit dosyaları (`workflun.lock`), araştırma/plan kayıtları ve TTY onayı için Workflun dışında paralel bir motor yazılmaz.
- **Nextflow / Snakemake muadili olmak:** Workflun zaten bunların üzerinde konumlanır ve gerektiğinde Nextflow adımlarını sarabilir; bu fabrika düşük seviyeli biyoinformatik akış motoru yerine geçmez.
- **Spesifikasyon dışı plansız geliştirme:** Uygulama kodları yalnızca bu belgede kilitlenen mimari sınırlar, güvenlik değişmezleri ve Bölüm 6 faz kabul kriterleri doğrultusunda yazılır.

---

## 2. Bilimsel Yaşam Döngüsü Mimarisi (Scientific Lifecycle Blueprint)

Araştırma döngüsü, her aşaması somut giriş/çıkış kapılarına ve gerçek Workflun/Antigravity komutlarına bağlanmış **8 durumlu bir durum makinesi (state machine)** olarak çalışır.

### 2.1 Durum Makinesi Diyagramı

```mermaid
stateDiagram-v2
    [*] --> S1_Intake : Yeni araştırma sorusu / veri seti

    state "1. Intake & Literatür / Lab-Memory Grounding" as S1_Intake
    state "2. Experimental Design & Protocol Spec" as S2_Design
    state "3. Human Gate #1 (Design & Budget Sign-off)" as S3_Gate1
    state "4. Reproducible Pipeline Implementation (Workflun)" as S4_Impl
    state "5a. Tier-1: Cheap Local Smoke Test" as S5a_Smoke
    state "5b. Tier-2: Gated Heavy Compute (Local/SLURM/Colab)" as S5b_Heavy
    state "6. Independent Adversarial Audit (Fresh Skeptic)" as S6_Audit
    state "7. Synthesis & Lab Memory Update (+ ve - Bulgular)" as S7_Synth
    state "8. Human Gate #2 (Scientific Sign-off & Next Cycle)" as S8_Gate2

    S1_Intake --> S2_Design : G/Q/A taslakları + Lab-Memory & Literatür özeti
    S2_Design --> S3_Gate1 : H/D/P protokolü + Accept eşikleri + Compute bütçesi

    S3_Gate1 --> S2_Design : Revizyon talebi (disputed / değişiklik)
    S3_Gate1 --> [*] : Proje / plan iptal (dropped)
    S3_Gate1 --> S4_Impl : TTY onayı (workflun confirm PNN status=active)

    S4_Impl --> S5a_Smoke : script check + lock --check + check --fast PASS

    S5a_Smoke --> S4_Impl : Smoke başarısız (şema/NaN/hata/süre aşımı)
    S5a_Smoke --> S5b_Heavy : Smoke PASS + bütçe & holdout kontrolü temiz

    S5b_Heavy --> S4_Impl : Altyapı/OOM düzeltmesi (explore/build plan)
    S5b_Heavy --> S6_Audit : provenance record + (confirm ise checkout repro)

    S6_Audit --> S4_Impl : REJECT_INTEGRITY / kod veya atıf hatası
    S6_Audit --> S2_Design : REJECT_METHODOLOGY (tasarım/leakage hatası)
    S6_Audit --> S7_Synth : PASS veya CONDITIONAL_PASS

    S7_Synth --> S8_Gate2 : Doğrulanmış CNN + plan verify + Lab Memory kaydı

    S8_Gate2 --> S1_Intake : Yeni hipotez / takip sorusu döngüsü
    S8_Gate2 --> S2_Design : Yeni plan sürümü (plan new --version-of)
    S8_Gate2 --> [*] : Hedef tamamlandı (workflun confirm GNN status=met / finish)
```

### 2.2 Aşama Bazlı Teknik Sözleşme

#### Aşama 1 — Intake & Literatür / Lab-Memory Grounding
- **Amaç:** Yeni araştırma hedefini netleştirmek, laboratuvarın geçmiş deneylerinde (pozitif ve negatif) aynı çıkmaz sokaklara tekrar girmemek ve mevcut literatürle zemini sağlamlaştırmak.
- **Sorumlu Ajanlar:** `Research Foreman` (başlatıcı) -> `Literature & Lab-Memory Agent` (salt-okunur araştırma).
- **Gerçek Komutlar & Araçlar:**
  - Proje başlangıcı: `workflun init && workflun add root` (yoksa), mevcut projede `workflun brief --depth open --json` ve `workflun status --json`.
  - Proje-üstü bellek taraması: `lab-memory/index.json` (veya FTS sorgusu) üzerinden ilgili veri seti, yöntem ve geçmiş `refuted`/`inconclusive` bulguların çekilmesi.
  - Literatür taraması: Yerelde zaten kurulu `scientific-literature` Antigravity eklentisinin skill/MCP araçları.
  - İlk araştırma kayıtları: `workflun research new goal ...`, `workflun research new question ...`, `workflun research new assumption ...`.
- **Çıkış Artefaktları:** `research/goal/G<NN>_*/README.md`, `research/question/Q<NN>_*/README.md`, `research/assumption/A<NN>_*/README.md`, `data/raw/` salt-okunur envanter özeti ve literatür/lab-memory brifingi.

#### Aşama 2 — Experimental Design & Protocol Spec
- **Amaç:** Kod yazılmadan önce yanlışlanabilir hipotezleri, veri bölme/holdout sınırlarını, istatistiksel test planını, başarı/ret eşiklerini ve hesaplama bütçesini kilitlemek.
- **Sorumlu Ajan:** `Methodologist / Statistician`.
- **Gerçek Komutlar & Araçlar:**
  - Hipotez kaydı: `workflun research new hypothesis ... --set question=Q<NN> --by agent`.
  - Veri sızıntısı önleme temeli: `workflun research new decision "<Başlık>" --set kind=foundation --set route=split --set discovery=<glob> --set validation=<glob>` (`route=pre-specified` veya `same-data` rotalarında ise `--set data=<glob>` kullanılır).
  - Plan taslakları: `workflun plan new --kind build|explore|confirm "<Başlık>" --set serves=G<NN>,Q<NN>` (`plan/P<NN>_<slug>/README.md` içinde makinece okunabilir `## Accept` metrik tablosu, `## Review` insan kontrol maddeleri, `## Tasks` listesi ve `budget` üst sınırı).
  - Compute bütçe tahmini: Tier-1 smoke süresi + Tier-2 tahmini çekirdek/GPU/SLURM saati ve Colab compute unit tahmini.
- **Çıkış Artefaktları:** `H<NN>`, `D<NN>` (`foundation`), `P<NN>` (`status: proposed`, `state: ready-to-agree`), istatistiksel güç/confounding kontrol listesi ve compute bütçe tablosu.

#### Aşama 3 — Human Gate #1 (Tasarım, Pre-Registration & Compute Bütçesi Onayı)
- **Amaç:** İnsan araştırmacının deneyi, holdout sınırlarını, hipotez kriterlerini ve harcanacak hesaplama bütçesini **kriptografik olarak doğrulanabilir şekilde** onaylaması.
- **Neden Ajanlar Bu Kapıyı Atlayamaz?** `workflun confirm` komutu yanıtı yalnızca doğrudan kullanıcının etkileşimli terminalinden (`/dev/tty`) veya `workflun serve` editör diyaloğundan okur. TTY'si olmayan bir ajan bu komutu çalıştırdığında Workflun işlemi reddeder ve hiçbir şey yazmaz.
- **Kullanıcının Çalıştırdığı Gerçek Komutlar:**
  ```bash
  workflun confirm settings registration=human budget=20
  workflun confirm G01 -m "Hedef onaylandı"
  workflun confirm Q01 -m "Soru onaylandı"
  workflun confirm D01 -m "Discovery/validation bölünmesi onaylandı"
  workflun confirm H01 -m "Hipotez ve eşikler pre-register edildi"
  workflun confirm P01 status=active -m "Build/Explore/Confirm planı ve bütçesi onaylandı"
  ```
- **Çıkış Durumu:** Git geçmişinde `Workflun-Confirmed: tty` ve `Workflun-Human:` trailer'ları ile mühürlenmiş `human: confirmed YYYY-MM-DD` kayıtları.

#### Aşama 4 — Reproducible Pipeline Implementation (Workflun)
- **Amaç:** Onaylanmış planı (`P<NN>`) deterministik, şeffaf ve Workflun sözleşmelerine %100 uyumlu adımlar halinde kodlamak.
- **Sorumlu Ajan:** `Pipeline Engineer`.
- **Gerçek Komutlar & Kurallar:**
  - `build`/`change` planları ana dalda; `explore`/`confirm` planları **mutlaka izole Workflun worktree'sinde** (`workflun scratch --plan P<NN>` -> `workspaces/<p>-<slug>/`).
  - Adım oluşturma: `workflun add step NN name`; ortak kodlar `src/` altında (`wf.use_src()` / `wf.src()`).
  - Her adım dizininde **tek giriş betiği** (`.py`, `.R` veya `.sh`), `config.yml` ve `serves: P<NN>` içeren `README.md`.
  - Path yasağı: Göreli yol (`../`, `../../data/`), `os.chdir()` / `setwd()` ve doğrudan `data/` veya `output/` yolu yazımı yasaktır; yalnızca `wf.input()`, `wf.output()`, `wf.output_dir()`, `wf.param()`, `wf.src()` kullanılır.
  - Kapı kontrolleri (Aşama 5'e geçiş için zorunlu):
    ```bash
    workflun lock
    workflun script check
    workflun lock --check
    workflun check --fast
    ```

#### Aşama 5 — İki Kademeli Çalıştırma (Two-Tier Execution)
- **Sorumlu Ajan:** `Compute Ops Runner` (analiz kodunu veya istatistiksel eşikleri değiştiremez).

##### Aşama 5a — Tier-1: Ucuz Yerel Smoke Test
- Tam veriye ve ücretli/kuyruklu compute'a geçmeden önce, `data/smoke/` (küçük deterministik alt-örneklem veya sentetik fixture) ya da smoke parametreleriyle yerel doğrulama yapılır:
  ```bash
  workflun run <steps> --local -m "tier1-smoke: P<NN> şema ve determinizm kontrolü"
  workflun watch --wait 5m --fail-fast
  ```
- **Smoke Kabul Kriteri:** Sıfır çıkış kodu, beklenen çıktı dosyalarının oluşması, `NaN`/`Inf`/boş tablo olmaması, `summary.tsv` (iki sütunlu `metric\tvalue` formatı) doğrulanabilirliği, bellek ve çalışma süresi tahmininin bütçe içinde kalması.

##### Aşama 5b — Tier-2: Kapılı Ağır Compute (Local / SLURM / Colab GPU)
Tier-1 smoke PASS + Human Gate #1 onayı doğrulanmadan `PreToolUse` kancası Tier-2 çalıştırmasını bloke eder. Üç hesaplama hedefi desteklenir:

1. **Yerel Ağır Çalıştırma (macOS / Linux Workstation):**
   - `config.yml`: `workflow.engine: local`, `runtime.type: host` (veya izole Conda için `mamba`).
   - Komutlar: `workflun run <steps> --local -m "P<NN>: <neden>"` -> `workflun watch --wait <süre> --record` (uzun işler parça parça `exit 2` kontrolüyle izlenir) -> `workflun provenance record --all`.
2. **Kurumsal / Akademik HPC SLURM:**
   - `config.yml`: `workflow.engine: slurm`, `env/guix/<name>/` veya `env/mamba/<name>/` (+ Apptainer konteyneri).
   - Komutlar: `workflun env <guix_profile>` veya `workflun env mamba-<name>` (tüm ortamlar için `workflun env --full-env`) -> `workflun run <steps> -m "P<NN>: <neden>"` (SLURM `--dependency=afterok` zincirleme) -> `workflun watch --wait <süre> --record`.
3. **Google Colab GPU (`colab-grab` / `colab-attach` Güvenli Akışı):**
   - Ham `colab new` döngüleri kesinlikle yasaktır. Kullanıcının `~/.local/bin/colab-grab` ve `~/.local/bin/colab-attach` araçları kullanılır:
     - **Ön kontrol (sıfır fatura):** `colab --auth=oauth2 usage` ve `colab --auth=oauth2 sessions`.
     - **İki Aşamalı Kuyruklama:** Hemen çalışmak için `colab-grab --gpu L4 -s l4_base`, gerekiyorsa arka planda `colab-grab --gpu A100 -s a100_work --allow-existing --log-file ~/.config/colab-cli/grab_a100.log` (HTTP 429 anında durur, çift A100 açmaz, `nvidia-smi` doğrular).
     - **Tarayıcı `[?]` Devralma / Çoklu Ajan Paylaşımı:** `colab-attach --gpu A100 -s a100_work` (sessiz CPU fallback'ini exit code `2` ile yakalar) ve izole kernel için `--config ~/.config/colab-cli/<worker>.json`.
     - **Workflun Provenance Köprüsü:** Eklenti kanonik adaptör şablonunu `skills/rf-execute/scripts/colab_exec_adapter.py` altında taşır ve proje kurulumu bunu `<project>/src/colab_exec_adapter.py` içine kopyalar (vendor). Workflun adımı `runtime: host` altında `wf.src()` / `wf.use_src()` aracılığıyla bu proje-içi `src/colab_exec_adapter.py` modülünü çağırır (böylece adaptörün tam Git sürümü `workflun.lock` ve launch commit içine mühürlenir): giriş dosyalarını ve `workflun script freeze` veya adım paketini Colab runtime'ına gönderir, `colab exec -s <session> -f ...` ile yürütür, tüm çıktıları + `colab_env_snapshot.json` (`nvidia-smi`, CUDA, `pip freeze`, wall-clock süresi) dosyasını `wf.output_dir()` içine indirir. Böylece Workflun'un launch commit, outputs commit ve `workflun provenance record` zinciri kesintisiz kalır. İş bitiminde boşta kalan VM `colab stop -s <session>` ile kapatılır.

##### Confirm Planı Özel Disiplini (Tek Atış + Reprodüksiyon)
`kind: confirm` planlarında Workflun motoru şu 3 adımı zorunlu kılar:
1. **Rehearsal (Prova):** `workspaces/<p>-<slug>/` içinde validation yerine **discovery** verisi üzerinde birebir aynı kod ve parametrelerle çalıştırma + `provenance record`.
2. **Tek Seferlik Deciding Run:** Yalnızca adımın `config.yml` girdi yolu validation'a alınır ve **bir kez** çalıştırılır (`workflun run` ikinci bir deciding run girişimini veya parametre değişikliğini reddeder).
3. **Bağımsız Reprodüksiyon:** `workflun checkout <run-id>/<step> --name repro-<p>` ile yeni bir checkout worktree'sinde adım yeniden çalıştırılır ve `provenance record` alınır; `workflun plan verify <P>` bu kaydı `reproduced: met` olarak doğrular.

#### Aşama 6 — Bağımsız Çekişmeli Bilimsel Denetim (Independent Adversarial Scientific Audit)
- **Amaç:** Pipeline'ı yazan veya çalıştıran ajanların doğrulama yanlılığını (confirmation bias) kırmak, veri sızıntısı, metodolojik kusur, sayısal tutarsızlık ve ödül istismarını yakalamak.
- **Sorumlu Ajan:** `Independent Skeptic / Scientific Auditor` (sıfır geçmişli, tamamen izole yeni bağlam).
- **Denetim Girdileri (Yalnızca Dondurulmuş Artefaktlar):**
  - `workflun check --json`, `workflun plan verify <P> --json`, `workflun provenance verify --all --json`, `workflun provenance closure <result> --json`, `workflun provenance compare <rehearsal> <deciding> --json`.
  - Plan (`plan/P<NN>/README.md`), Hipotez (`research/hypothesis/H<NN>/README.md`), Foundation kararı (`D<NN>`), ilgili adım kodları (`workflow/<step>/`), `workflun.lock`, çalışma logları (`.out.log`, `.err.log`, `.meta.json`, `*.reads/*.jsonl`) ve özet tablolar (`summary.tsv`, `verdict.tsv`).
- **Denetim Çıktısı (Zorunlu JSON Şeması):**
  - `verdict`: `PASS | CONDITIONAL_PASS | REJECT_METHODOLOGY | REJECT_INTEGRITY`
  - `checks`: `{data_leakage, statistical_validity, numeric_fidelity, reproducibility, negative_control_sanity, scope_creep}`
  - `blocking_findings[]`, `non_blocking_warnings[]`, `required_remediations[]`.

#### Aşama 7 — Sentez & Lab Memory Güncellemesi (Pozitif + Negatif Bulgular)
- **Amaç:** Denetimden geçen bulguları (ister `supported`, ister `refuted`, `inconclusive` veya `invalid` olsun) doğrulanmış sayısal atıflarla kalıcı araştırma kaydına ve proje-üstü Lab Memory'ye işlemek.
- **Sorumlu Ajanlar:** `Research Foreman` + `Literature & Lab-Memory Agent`.
- **Gerçek Komutlar:**
  - Sayısal değer çekme ve atıf üretme (el ile sayı kopyalamak yasaktır):
    ```bash
    workflun provenance value <record> summary.tsv --metric <metric_name> --json
    # Üretilen atıf biçimi: [0.12](wf:run/7d3b23c49ead7351/root-05_de/summary.tsv#fdr)
    ```
  - Sonuç kaydı oluşturma:
    ```bash
    workflun research new conclusion "<Başlık>" \
      --set level=<0..4> --set from=P<NN> --set hypothesis=H<NN> \
      --set outcome=<supported|refuted|inconclusive|invalid> --set answers=Q<NN> --by agent
    ```
  - Plan doğrulama & kapatma: `workflun plan verify P<NN>` -> `workflun plan set P<NN> status=done -m "..."` -> `workflun check --json` (`ok: true` zorunlu).
  - Proje-üstü `lab-memory` güncellemesi: `lab-memory/entries/LM-YYYY-NNNN.yaml` + `.md` yazımı ve `lab-memory/index.json` güncellemesi.

#### Aşama 8 — Human Gate #2 (Bilimsel Onay & Sonraki Hipotez)
- **Amaç:** İnsan araştırmacının denetim raporunu, bulguları ve sayısal kanıtları inceleyip bilimsel kararı mühürlemesi.
- **Kullanıcının Çalıştırdığı Gerçek Komutlar:**
  ```bash
  workflun confirm P<NN> review -m "Görsel ve metodolojik inceleme tamamlandı"
  workflun confirm C<NN> -m "Sonuç onaylandı"        # veya: workflun confirm C<NN> --dispute
  workflun confirm Q<NN> status=answered -m "..."
  workflun confirm G<NN> status=met -m "..."         # tüm hedefler tamamsa: workflun finish
  ```
- **Çıktı:** Proje kapanışı veya Lab Memory'den beslenen yeni bir hipotez döngüsü (Aşama 1'e dönüş).

---

## 3. Ajan Kadrosu ve Bağlam İzolasyonu Sözleşmesi (Agent Roster & Context Isolation Contract)

Fabrika, her biri tek bir bilişsel role ve kesin çıktı şemasına sahip **6 uzman ajandan** oluşur. Antigravity'nin yerleşik eklenti mimarisi (`builtin/skills/plugin/SKILL.md`, `agy-customizations/docs/plugins.md`) ve tek-rol persona deseniyle uyumlu olarak **uzman personalar birbirini doğrudan çağırmaz**; orkestrasyon üst katmandaki `Research Foreman` / `run_workflow` betiği (veya gerektiğinde `/swarm` koordinatörü) tarafından yürütülür.

### 3.1 Ajan Rolleri ve Yetki Matrisi

| Ajan (`type_name`) | Temel Rol | Çalışma Modu | Yazma Yetkisi | Model Katmanı (Öneri) |
| :--- | :--- | :--- | :--- | :--- |
| `research-foreman` | Yaşam döngüsü orkestrasyonu, durum yönetimi, insan kapısı hazırlığı | Ana oturum / `run_workflow` sürücüsü | Yalnızca plan/araştırma koordinasyonu & özet artefaktları | `inherit` / `pro` |
| `literature-memory` | Literatür taraması, `lab-memory` sorgusu & sentez/kayıt | `run_workflow` / subagent | Yalnızca `lab-memory/` (Aşama 7'de) ve `research/{goal,question,assumption,conclusion}` taslakları | `flash` (tarama) / `pro` (sentez) |
| `research-methodologist` | Hipotez (`H`), foundation (`D`), deney tasarımı (`P`), istatistiksel güç & kabul eşikleri | `run_workflow` / subagent | Yalnızca `research/{hypothesis,decision,assumption}` ve `plan/P<NN>/README.md` | `pro` / `inherit` |
| `pipeline-engineer` | Workflun adımları (`workflow/NN_*/`), `src/`, `env/` tanımları, birim/smoke hazırlığı | `run_workflow` (Workflun worktree hedefli) | Yalnızca `workflow/`, `src/`, `env/`, `data/smoke/` | `inherit` / `pro` |
| `compute-ops` | Tier-1 smoke, Tier-2 Local/SLURM/Colab GPU yürütme, izleme (`watch`), `provenance record` | `run_workflow` / subagent | Yalnızca çalıştırma çıktıları (`output/`), `workflun.lock`, Colab oturum yönetimi (`~/.config/colab-cli/`) | `flash` / `inherit` |
| `research-skeptic` | Çekişmeli bilimsel denetim, veri sızıntısı & sayısal sadakat doğrulaması | **Mutlaka fresh-context `run_workflow` ajanı** | **SIFIR YAZMA YETKİSİ (Strictly Read-Only)** — yalnızca JSON denetim raporu döndürür | `pro` / `inherit` (yüksek muhakeme) |

### 3.2 Ajan Bazlı Ayrıntılı Sözleşmeler

#### 1. Research Foreman (`research-foreman`)
- **Kesin Girdiler:** Kullanıcı araştırma isteği, `workflun status --detailed --json`, `workflun brief --depth open --json`, uzman ajanların JSON çıktıları.
- **Kesin Çıktılar:** Yaşam döngüsü durum geçişleri, kullanıcı için hazırlanmış Human Gate #1 / #2 onay brifingleri (kopyalanıp terminalde çalıştırılacak kesin `workflun confirm ...` komutlarıyla birlikte), `run_workflow` orkestrasyon çağrıları.
- **İzin Verilen Araçlar:** `read_file`, `run_workflow`, `run_command` (yalnızca salt-okunur `workflun status|brief|check|plan show|research show`), `swarm` (yalnızca kullanıcı isterse).
- **Yasaklanan Eylemler:** Analiz kodu yazmak, ham veriye yazmak, `workflun confirm` taklit etmeye çalışmak, Skeptic raporu olmadan Aşama 7'ye geçmek, ağır compute başlatmak.

#### 2. Literature & Lab-Memory Agent (`literature-memory`)
- **Kesin Girdiler:** Araştırma sorusu/konusu, `lab-memory/index.json` ve ilgili `LM-*.yaml` dosyaları, `scientific-literature` eklentisi araçları, Aşama 7'de denetimden geçmiş `workflun brief --json` ve `workflun provenance value` çıktıları.
- **Kesin Çıktılar:**
  - Aşama 1: `IntakeGroundingReport` JSON (`prior_lab_failures[]`, `prior_lab_successes[]`, `literature_summary[]`, `dataset_constraints[]`, `recommended_baselines[]`).
  - Aşama 7: `lab-memory/entries/LM-YYYY-NNNN.{yaml,md}` + güncellenmiş `lab-memory/index.json`.
- **İzin Verilen Araçlar:** `read_file`, `search_web`, `scientific-literature` MCP/skill araçları, Aşama 7'de `write_file`/`edit_file` (yalnızca `lab-memory/` ve `research/` taslakları), `run_command` (salt-okunur `workflun provenance value`, `workflun brief`).
- **Yasaklanan Eylemler:** `workflow/`, `src/`, `data/raw/`, `data/input/` dosyalarını değiştirmek; deney çalıştırmak; `workflun provenance value` ile doğrulanmamış sayısal sonuç yazmak.

#### 3. Methodologist / Statistician (`research-methodologist`)
- **Kesin Girdiler:** `IntakeGroundingReport`, veri şeması & örneklem boyutları (yalnızca metadata/şema — **validation seti verileri ve özet istatistikleri GİZLİDİR**), mevcut `research/` kayıtları.
- **Kesin Çıktılar:** `ExperimentalProtocolSpec` JSON + `research/hypothesis/H<NN>/README.md`, `research/decision/D<NN>/README.md` (`kind: foundation`), `plan/P<NN>/README.md` (`## Accept`, `## Review`, `budget`, güç analizi, negatif kontroller, confounding azaltma planı).
- **İzin Verilen Araçlar:** `read_file`, `run_command` (`workflun research new|set|check`, `workflun plan new|set|check`, küçük istatistiksel güç hesabı betikleri — gerçek veri okumadan), `write_file`/`edit_file` (yalnızca `research/` ve `plan/`).
- **Yasaklanan Eylemler:** Validation holdout dosyalarını okumak; sonuçları gördükten sonra `H<NN>` kriterini veya `## Accept` eşiğini gevşetmek (p-hacking / HARKing); pipeline üretim kodunu değiştirmek; `workflun run` çağırmak.

#### 4. Pipeline Engineer (`pipeline-engineer`)
- **Kesin Girdiler:** Onaylanmış (`status: active`) `plan/P<NN>/README.md`, `D<NN>`, `H<NN>`, `data/smoke/` şeması, mevcut `workflow/` ve `src/` dosyaları.
- **Kesin Çıktılar:** Workflun adımları (`workflow/NN_name/{config.yml,README.md,<entry_script>}`), ortak modüller (`src/`), ortam tanımları (`env/mamba/` veya `env/guix/`), güncel `workflun.lock`, temiz `workflun script check` & `workflun check --fast` raporu.
- **İzin Verilen Araçlar:** `read_file`, `write_file`, `edit_file` (yalnızca `workflow/`, `src/`, `env/`, `data/smoke/` ve ilgili worktree içinde), `run_command` (`workflun add`, `workflun scratch`, `workflun lock`, `workflun script check`, `workflun env`, `pytest` birim testleri).
- **Yasaklanan Eylemler:** `data/raw/` veya `data/input/` dosyalarını değiştirmek; `research/hypothesis/` veya `plan/P<NN>/README.md` `## Accept` eşiklerini değiştirmek; Tier-2 ağır compute veya Colab GPU başlatmak; validation verisine erişmek; hardcoded göreli yol veya `os.chdir()` kullanmak.

#### 5. Compute Ops Runner (`compute-ops`)
- **Kesin Girdiler:** `workflun script check` + `workflun lock --check` geçmiş adım seçimi, onaylı `P<NN>` bütçesi, hedef profil (`local`, `slurm`, `colab-gpu`).
- **Kesin Çıktılar:** `ExecutionReceipt` JSON (`tier`, `engine`, `run_id`, `launch_commit`, `outputs_commits[]`, `job_statuses[]`, `wall_clock_sec`, `gpu_hardware`, `smoke_passed`, `repro_run_id`, `teardown_confirmed`).
- **İzin Verilen Araçlar:** `read_file`, `run_command` (`workflun run`, `workflun watch`, `workflun provenance record`, `workflun checkout`, `workflun status`, `colab-grab`, `colab-attach`, `colab status|exec|stop`, `squeue`/`sacct`).
- **Yasaklanan Eylemler:** Analiz mantığını (`workflow/*/*.py|.R|.sh`, `src/`), hipotezleri (`research/`) veya kabul eşiklerini (`plan/`) düzenlemek; Tier-1 smoke geçmeden Tier-2 başlatmak; ham `colab new` döngüsü çalıştırmak; iş bittikten sonra Colab GPU'yu açık bırakmak.

#### 6. Independent Skeptic / Scientific Auditor (`research-skeptic`)
- **Kesin Girdiler (Salt-Okunur Paket):** `workflun check --json`, `workflun plan verify <P> --json`, `workflun provenance verify --all --json`, `workflun provenance closure <result> --json`, `workflun provenance compare` çıktısı, dondurulmuş `research/`, `plan/`, `workflow/` kodları, `workflun.lock`, çalışma logları (`.out.log`, `.err.log`, `.meta.json`, `*.reads/*.jsonl`), sonuç tabloları.
- **Kesin Çıktılar:** Zorunlu şemalı `ScientificAuditReport` JSON (`verdict`, `severity_counts`, `checks`, `numeric_spot_checks[]`, `blocking_findings[]`, `warnings[]`, `remediation_targets[]`).
- **İzin Verilen Araçlar:** Yalnızca `read_file` ve salt-okunur `run_command` (`workflun status|brief|check|plan verify|plan show|research show|provenance verify|trace|closure|compare|value|identity`, `git log|show|diff`).
- **Yasaklanan Eylemler:** Herhangi bir dosya yazmak/düzenlemek (`write_file`, `edit_file` tamamen yasak); kod düzeltmek ("denetçi raporlar, yazar düzeltir"); `workflun run` veya herhangi bir mutasyon komutu çalıştırmak; Pipeline Engineer'ın sohbet geçmişini veya gerekçelendirme notlarını okumak.

### 3.3 Bağlam İzolasyonu ve Bilgi Duvarları (Information Barriers)

Bilimsel ajan sistemlerinde en sinsi hata modu **paylaşılan sohbet bağlamından doğan doğrulama yanlılığıdır (confirmation bias)** ve **ödül istismarıdır (reward hacking)**. Bunu önlemek için 5 sert bilgi duvarı tanımlanır:

| Bilgi Duvarı | İzole Edilen Ajan | Görmesi Yasaklanan Bilgi | Teknik Uygulama Mekanizması |
| :--- | :--- | :--- | :--- |
| **Duvar 1 — Goldfish Denetim İzolasyonu** | `research-skeptic` | Foreman, Engineer ve Ops ajanlarının sohbet geçmişi, ara başarısız denemeleri ve "neden bu sonuç iyi" yorumları | `run_workflow` içinde taze `await agent(..., type_name="research-skeptic", schema=AUDIT_SCHEMA)` çağrısı (Antigravity `run_workflow` ajanları birbirinin geçmişini görmez) + dönüşte orkestratörün `git status --porcelain` salt-okunur doğrulaması |
| **Duvar 2 — Kör Tasarım (Blinded Design)** | `research-methodologist` | `validation` holdout veri seti içerikleri ve keşif dışı sonuç metrikleri | Yalnızca şema/örneklem özeti verilir; global `PreToolUse` hook'u aktif `D<NN>` (`foundation`) validation glob okumalarını (onaylı `confirm` deciding run dışında) bloklar + Workflun `run` holdout koruması |
| **Duvar 3 — Eşik / Kod Ayrımı** | `pipeline-engineer` | `plan/P<NN>/README.md` (`## Accept`) ve `research/hypothesis/` yazma erişimi | `run_workflow` içinde her Engineer turu sonrası orkestratörün `git status --porcelain` yol-kapsamı doğrulaması (`workflow/`, `src/`, `env/`, `data/smoke/` dışı değişiklik reddi) + Workflun `accept_changed` / `changed_since_confirmed` motor kontrolleri; izole `agy -p --no-server` çalıştırmalarında ayrıca `RF_AGENT_ROLE` hook kontrolü |
| **Duvar 4 — Çalıştırma / Mantık Ayrımı** | `compute-ops` | Analiz kodu ve istatistiksel parametre düzenleme yetkisi | `run_workflow` sonrası orkestratör yol-kapsamı diff doğrulaması (`workflow/*/*.py|.R|.sh` ve `src/` değişmemiş olmalı) + `workflun lock --check`; izole `agy -p --no-server` çalıştırmalarında ayrıca `RF_AGENT_ROLE` hook kontrolü |
| **Duvar 5 — İnsan / Ajan Yetki Ayrımı** | Tüm 6 ajan | İnsan onayı yazma (`human: confirmed`) | Workflun `confirm` fiziksel `/dev/tty` zorunluluğu + `workflun check` doğrulaması |

> [!IMPORTANT]
> **Doğrulanmış Antigravity Eklenti ve Hook Kısıtları:** Antigravity'nin yerleşik eklenti ve hook dokümantasyonuna (`builtin/skills/plugin/SKILL.md`, `agy-customizations/docs/hooks.md`, `run-workflow/SKILL.md`) ve `agy plugin validate` doğrulayıcısına göre:
> 1. Eklenti ajan dosyaları (`agents/<role>.md`) yalnızca `name` ve `description` frontmatter alanlarını kullanır (`hooks`, `mcpServers`, `permissionMode` tanımlanmaz); tüm hook'lar eklenti kökündeki `hooks.json` içindedir.
> 2. `PreToolUse` hook'unun `stdin` JSON yükünde (`conversationId`, `workspacePaths`, `transcriptPath`, `artifactDirectoryPath`, `modelName`, `lastUserInput`, `hookEventName`, `cwd`, `toolCall`, `stepIdx`) ajan rolü alanı bulunmaz ve `run_workflow` `agent(...)` primiği alt ajan başına özel ortam değişkeni kabul etmez.
> 3. Bu nedenle teknik zorlama iki katmana ayrılır: **(a) Oturum-bağımsız global `PreToolUse` kancaları** (`data/raw` & `data/input` yazma engeli, ham `colab new` engeli, ağır compute kapısı, aktif `D<NN>` validation-glob koruması) + OS dosya izinleri (`chmod -R a-w`) + Workflun motor korumaları; **(b) Rol-bazlı kapsam zorlaması** — `run_workflow` içinde her `await agent(...)` dönüşünde orkestratörün yaptığı deterministik `git status --porcelain` / diff yol-kapsamı doğrulaması, izole `agy -p --no-server` çağrılarında ise buna ek olarak `RF_AGENT_ROLE` ortam değişkeni + `--sandbox`.

---

## 4. Veri, Soykütüğü (Provenance) ve Lab Memory Spesifikasyonu

### 4.1 Salt-Okunur `data/raw/` Değişmezi ve 4 Katmanlı Koruma

Ham araştırma verileri hiçbir koşulda ajan veya pipeline adımı tarafından değiştirilemez, üzerine yazılamaz veya silinemez.

**Dizin Sınır Sözleşmesi:**
- `data/raw/` — **Kutsal Salt-Okunur Kaynak:** Dışarıdan gelen ham veriler (FASTQ, ham ölçüm tabloları, klinik/deney kayıtları). Hiçbir ajan veya adım buraya yazamaz.
- `data/input/` — **Workflun Giriş Katmanı:** `data/raw/` verisinin Workflun tarafından takip edilen (`data.big` + `workflun data link` ile Git-LFS'e salt-okunur hardlink/CoW bağlı) kanonik proje girdisi. Ajanlar tarafından yerinde düzenlenemez.
- `data/smoke/` — **Tier-1 Smoke Fixture:** Küçük, deterministik, versiyonlanmış alt-örneklem veya sentetik doğrulama verisi.
- `output/intermediate/NN_name/` — Her Workflun adımının yalnızca kendi `wf.output()` / `wf.output_dir()` çağrısıyla yazdığı ara çıktılar (Git/LFS ile commit edilir).
- `output/results/` — Yayın figürleri, son tablolar ve raporlar.

**4 Katmanlı Savunma (Defense-in-Depth):**

| Katman | Mekanizma | Fail Modu | Koruduğu Yüzey |
| :--- | :--- | :--- | :--- |
| **Katman 1 (Temel — OS/FS)** | `chmod -R a-w data/raw/` (ve isteğe bağlı macOS `chflags uchg` / Linux `chattr +i` / konteyner `:ro` mount) | **Fail-Closed** | Her türlü script, shell komutu ve ajan yazma girişimi |
| **Katman 2 (Workflun Engine)** | `workflun data link` (salt-okunur LFS hardlink), `workflun script check` (hardcoded `data/` yazımını yakalar), `workflun provenance verify` (`edited`, `read` ihlalleri) | **Fail-Closed** | Kayıt dışı okuma/yazma, sessiz veri değişikliği |
| **Katman 3 (Antigravity Hook)** | Plugin kökü `hooks.json` -> `PreToolUse` (`matcher: "write_file\|edit_file\|run_command"`) -> `hooks/guard_raw_data.py` -> çıkış `0` + `{"decision": "deny", "reason": "..."}` | **Fail-Open*** (kurumsal politika hook'u ise Fail-Closed) | Ajanın `write_file`/`edit_file` veya `rm`/`mv`/`>`/`sed -i` gibi shell komutlarıyla `data/raw/` veya `data/input/` hedeflemesini anında engelleme |
| **Katman 4 (Kural Katmanı)** | `rules/AGENTS.md` açık yasağı | Rehberlik | Ajanın baştan ihlal planlamasını önleme |

> [!WARNING]
> Antigravity `docs/hooks.md` dokümanına göre kullanıcı ve workspace düzeyindeki `hooks.json` betikleri hata/timeout/geçersiz JSON durumunda **fail-open** davranır (yalnızca kurumsal zorunlu `PreToolUse` hook'ları ve sandbox fail-closed'dır). Bu yüzden Katman 1 (OS izinleri) ve Katman 2 (Workflun) asla devre dışı bırakılmayan **zorunlu fail-closed tabandır**.

### 4.2 4-Tuple Reproducibility Lock (Workflun Provenance Üzerinden)

Her bilimsel çıktının yeniden üretilebilmesi için aşağıdaki **4-tuple kilit** eksiksiz ve kriptografik olarak bağlı olmak zorundadır:

```text
ReproducibilityLock = (git_commit, config_lock, input_data_hash, env_lock)
```

| Bileşen | Workflun v0.0.9 Gerçek Karşılığı | Doğrulama Komutu | Notlar (macOS / Colab Tamamlayıcıları) |
| :--- | :--- | :--- | :--- |
| **1. `git_commit`** | Launch commit (`Workflun-Phase: launch`, `Workflun-Run-Id`, `Workflun-Plan`) + Outputs commit (`Workflun-Identity`, `workflun-provenance` Git note) | `workflun provenance verify --all` | Kodun çalıştığı anki tam ağaç (`.workflun/runs/<run-id>/`) ve sonuç ağacı Git SHA'sı ile sabitlenir. |
| **2. `config.yml`** | Kök `config.yml` + adım `workflow/<step>/config.yml` -> çözümlenmiş kanonik JSON `workflow/<step>/workflun.lock` (`definition` + `wiring`) | `workflun lock --check` | Makineden bağımsız kanonik JSON; gizli anahtarlar asla düz metin tutulmaz (yalnızca ad + HMAC). |
| **3. `input_data_hash`** | Her girdi slotunun Git blob ID / Git-LFS SHA-256 pointer'ı + çalışma anı `workflow/<step>/logs/*.reads/*/*.jsonl` parmak izleri -> `execution_id` | `workflun provenance identity <rec> --json` | Bildirilmemiş dosya okunursa `provenance verify` `read` hatası verir. |
| **4. `env/lockfile`** | `env/guix/<name>/workflun.lock` (kanal commit + store path) veya `env/mamba/<name>/workflun.lock` | `workflun status --json` & `workflun provenance closure <res>` | **`runtime.type: host` (macOS) veya Colab GPU için zorunlu ek:** Proje `.venv` kilidi (`uv.lock` / `requirements.lock`) + çalışma anında `wf.output("env_snapshot.json")` (Python/R sürümü, `pip freeze`, `nvidia-smi`, CUDA, OS/CPU) çıktısı outputs commit'e dahil edilir. |

**Tam Yeniden Üretim Kapanışı:**
- `workflun provenance closure <result> --json`: Bir sonucun yeniden üretilmesi için gereken tüm üst akış kayıtlarını, ham yaprak dosyaları (`data`, `orphan`, `captured`) ve ortamları listeler. `orphan`, `unversioned` veya `ambiguous` yaprak varsa Skeptic bunu **`REJECT_INTEGRITY`** olarak işaretler.
- `workflun checkout <run-id>/<step> --name repro-<id>`: Kaydın tam kod ve girdisini izole bir workspace'te yeniden kurar. Aynı `execution_id` ile farklı çıktı üretilirse `workflun provenance verify` **`not-deterministic`** bulgusu verir.

### 4.3 Lab Memory Şeması (Makine + İnsan Okunur; Pozitif + Negatif Bulgular)

Workflun'un `research/` ve `plan/` dizinleri **proje-içi** kanonik hafızayı tutar. Ancak bir araştırma grubunda veya araştırmacının ardışık projelerinde edinilen derslerin (özellikle **neyin işe yaramadığının**) proje sınırını aşması gerekir. Bu yüzden iki katmanlı bir bellek mimarisi kurulur:

1. **Katman A — Proje İçi Kanonik Defter (Workflun Native):** `research/{goal,question,hypothesis,assumption,decision,conclusion}/` ve `plan/P<NN>_*/`.
2. **Katman B — Proje-Üstü Lab Memory (`lab-memory/`):** Her sonuçlanmış (veya başarısız/iptal edilmiş) deneyden türetilen, hem insanın okuyabileceği Markdown (`LM-YYYY-NNNN.md`) hem de ajanların filtreleyebileceği yapılandırılmış YAML/JSON (`LM-YYYY-NNNN.yaml` + `index.json`).

**Kanonik `lab-memory/entries/LM-YYYY-NNNN.yaml` Şeması:**

```yaml
schema_version: 1
id: "LM-2026-0042"
created_at: "2026-12-22T12:30:00Z"
project:
  name: "organoid-ifn-screen"
  repo_url_or_path: "/Users/azizcetin/projects/organoid-ifn-screen"
  workflun_ids:
    goal: "G01"
    question: "Q01"
    hypothesis: "H01"
    plan: "P03"
    conclusion: "C01"
    foundation_decision: "D01"
classification:
  domain_tags: ["transcriptomics", "organoids", "interferon"]
  outcome: "refuted"             # supported | refuted | inconclusive | invalid | abandoned_method
  evidence_level: 2              # Workflun conclusion level: 0..4
  human_confirmed: true
  human_confirmed_date: "2026-12-22"
  audit_verdict: "PASS"          # PASS | CONDITIONAL_PASS
provenance_lock:                 # 4-Tuple Reproducibility Lock
  launch_commit: "a1b2c3d4e5f6"
  outputs_commit: "7d3b23c49ead"
  run_id: "7d3b23c49ead7351"
  step_target: "root-20_measure"
  definition_id: "<git-blob-sha>"
  execution_id: "<git-blob-sha>"
  env_lock_ref: "env/mamba/rnaseq/workflun.lock"
  input_data_fingerprints:
    - slot: "validation"
      path: "output/intermediate/02_split/validation.tsv"
      blob_id: "<git-blob-sha>"
verified_metrics:                # Yalnızca `workflun provenance value` çıktıları
  - metric: "mean_diff"
    value: "-0.112"
    citation: "[-0.112](wf:run/7d3b23c49ead7351/root-20_measure/verdict.tsv#mean_diff)"
  - metric: "fdr"
    value: "0.41"
    citation: "[0.41](wf:run/7d3b23c49ead7351/root-20_measure/summary.tsv#fdr)"
scientific_summary:
  claim_tested: "Drug X reduces paired donor IFN score by at least -0.3 on validation."
  finding: "Refuted on held-out validation donors (mean_diff = -0.112, FDR = 0.41); discovery effect (-0.622) was driven by donor batch B02."
  failure_mode: "batch_confounding"   # null | data_leakage | batch_confounding | underpowered | oom | non_convergence | metric_artifact
  lessons_for_future_intake:
    - "Always stratify discovery/validation split by donor AND processing batch."
    - "Batch B02 in cohort_v1 exhibits elevated baseline IFN variance; include batch covariate."
compute_profile:
  tier1_smoke_seconds: 8
  tier2_engine: "local"          # local | slurm | colab-gpu
  tier2_hardware: "Apple M3 Max CPU"
  tier2_wall_seconds: 142
  estimated_cost_usd: 0.0
```

**Negatif Sonuç Politikası (Anti-File-Drawer Rule):**
- `outcome: refuted`, `inconclusive` veya `invalid` olan her hipotez/plan da en az `supported` bulgular kadar zorunlu olarak `research/conclusion/` ve `lab-memory/entries/` içine işlenir.
- Aşama 1 (`Intake`), yeni bir deney tasarlamadan önce `lab-memory/index.json` üzerinde `domain_tags` + `failure_mode` eşleşmesi yaparak geçmiş negatif bulguları zorunlu olarak Methodologist'e iletir.

### 4.4 Anti-Reward-Hacking ve Sayısal Sadakat (Numeric Fidelity) Protokolü

1. **Validation Holdout & Tek Atış (One-Shot) Kilidi:**
   - Foundation kararı (`D<NN>`, `kind: foundation`, `route: split` veya `pre-specified`) validation globlarını tanımlar.
   - `workflun run` motoru, `explore` planlarından, sandbox'lardan (`scratch --for`) veya plan-dışı adımlardan validation dosyalarının okunmasını **çalıştırma öncesi reddeder**.
   - `confirm` planında önce discovery üzerinde prova (`rehearsal`), ardından yalnızca girdi değişikliğiyle validation üzerinde **tek bir deciding run** yapılır; ikinci deneme motor tarafından reddedilir.
2. **Kabul Eşiği Değişmezliği:**
   - `plan/P<NN>/README.md` içindeki `## Accept` tablosu planın ilk launch'ından sonra değiştirilirse Workflun bunu `workflun status --json`, `workflun plan show <P> --json` ve `workflun plan verify <P> --json` çıktılarında boş olmayan açıklayıcı `accept_changed` (`string`) alanı olarak raporlar (`confirm` planlarında ilk launch sonrası düzenlemeler `plan set` ve `run` tarafından ayrıca aktif olarak reddedilir). İnsan onayından (`Human Gate #1`) sonraki metin/eşik değişiklikleri de `plan show <P> --json` ve `plan verify <P> --json` içindeki `changed_since_confirmed` (`array` of `string`) listesinde yakalanır. Skeptic, `accept_changed` veya `changed_since_confirmed` doluysa anında `REJECT_INTEGRITY` verir.
3. **Sıfır Uydurma Sayı (Cryptographic Numeric Fidelity):**
   - Sonuç metinlerinde (`C<NN>`), plan `## Result` bölümlerinde ve `lab-memory` kayıtlarında geçen her ampirik sayısal değer, **`workflun provenance value <record> <file> --metric <name>|--line <n>`** ile üretilmiş `[değer](wf:run/<run>/<project>-<step>/<file>#<metric|L<n>>)` atfıyla yazılır.
   - `workflun research check`, `workflun plan verify` ve `workflun check`, metindeki değeri kayıttaki gerçek dosyadan geri okuyup karşılaştırır; **elle yazılmış veya yuvarlama sapması taşıyan tek bir sayı bile doğrulamayı kırar (exit 1)**.
   - Skeptic ek olarak atıfsız ("çıplak") nicel iddiaları tarar; kanıtsız sayısal iddia bloklayıcı bulgudur.
4. **Hileli Yardımcı Betik ve Gizli Okuma Tespiti:**
   - `workflun script check` dinamik/hesaplanmış yol adlarını (`"tab" + "les"`) veya helper dışı `data/`/`output/` erişimlerini reddeder.
   - Runtime `*.reads/*.jsonl` günlükleri ile `provenance verify` karşılaştırması, bildirilmeyen bir dosyanın okunması halinde `read` hatası üretir.

---

## 5. Antigravity + Workflun Somut Paketleme ve Mimari

### 5.1 Dosya Sistemi Düzeni (Filesystem Layout)

#### A. Monorepo ve Antigravity Eklenti Paketi (`/Users/azizcetin/Desktop/Research Factory`)
`builtin/skills/plugin/SKILL.md` ve `agy-customizations/docs/plugins.md` kurallarına tam uyumlu temiz **monorepo düzeni**: saf Antigravity eklenti kökü `plugin/` alt dizininde izole edilir (`agy plugin validate --strict "/Users/azizcetin/Desktop/Research Factory/plugin"` uyarısız geçecek şekilde). `hooks.json` mutlaka `plugin/` kökündedir; üst-düzey `workflows/` klasörü yerine Python orkestratörleri ve şemalar (Faz 2 / `v0.2`) `plugin/skills/rf-orchestrate/scripts/` + `references/schemas/` altında paketlenir; kullanılmadığında `plugin/mcp_config.json` **hiç oluşturulmaz** (boş dosya strict JSON doğrulamasını kırar).

```text
/Users/azizcetin/Desktop/Research Factory/   # Ana monorepo Git kökü
├── README.md                                # Proje özeti, kurulum/doğrulama komutları ve v0.1 hızlı başlangıç
├── .gitignore                               # Python/macOS önbellekleri + pilot .workflun/ ve workspaces/
├── docs/
│   └── research-factory-spec.md             # Bu kilitlenmiş mimari spesifikasyon (SPEC-SRF-001, v0.1.0-locked)
├── plugin/                                  # SAF Antigravity eklenti kökü (`agy plugin validate --strict` hedefi)
│   ├── plugin.json                          # Native Antigravity manifesti (name: "scientific-research-factory", version, author, description)
│   ├── hooks.json                           # KÖKTE ZORUNLU: SessionStart, PreToolUse, Stop
│   ├── hooks/
│   │   ├── guard_raw_data.py                # [v0.1] PreToolUse: data/raw & data/input yazma + raw colab new + izole agy -p rol engeli
│   │   ├── session_brief.py                 # [v0.1] SessionStart: Workflun projesi ise `workflun brief --depth glance` enjeksiyonu
│   │   ├── stop_verify.py                   # [v0.1] Stop: kayıt edilmemiş bitmiş iş veya `workflun check --fast` hatası kontrolü
│   │   └── gate_heavy_compute.py            # [v0.2] PreToolUse: Human Gate #1 & Tier-1 smoke olmadan Tier-2/Colab/SLURM engeli
│   ├── rules/
│   │   └── AGENTS.md                        # Birleşik eklenti kuralları (<24 KB kural sınırına uyumlu!)
│   ├── agents/                              # 6 uzman persona (frontmatter: yalnızca name, description)
│   │   ├── research-foreman.md
│   │   ├── literature-memory.md
│   │   ├── research-methodologist.md
│   │   ├── pipeline-engineer.md
│   │   ├── compute-ops.md
│   │   └── research-skeptic.md
│   └── skills/                              # Progressive disclosure runbook'ları + (v0.2) orkestrasyon betikleri
│       ├── rf-intake/SKILL.md               # [v0.1]
│       ├── rf-design/SKILL.md               # [v0.1]
│       ├── rf-pipeline/SKILL.md             # [v0.1]
│       ├── rf-audit/                        # [v0.1]
│       │   ├── SKILL.md
│       │   └── references/audit_rubric.md
│       ├── rf-synthesize/                   # [v0.1] (+ v0.2 sync_lab_memory.py)
│       │   ├── SKILL.md
│       │   └── scripts/sync_lab_memory.py   # [v0.2] Workflun conclusion -> lab-memory YAML/MD + index.json
│       ├── rf-orchestrate/                  # [v0.2] `run_workflow(ScriptPath=...)` orkestratörleri ve şemaları
│       │   ├── SKILL.md
│       │   ├── scripts/
│       │   │   ├── research_cycle.py        # Fazlı, bütçe sınırlı, post-turn diff kontrollü ana orkestratör
│       │   │   └── audit_only.py            # Bağımsız çekişmeli fresh-context Skeptic iş akışı
│       │   └── references/schemas/
│       │       ├── intake_grounding.schema.json
│       │       ├── protocol_spec.schema.json
│       │       ├── execution_receipt.schema.json
│       │       └── audit_report.schema.json
│       └── rf-execute/                      # [v0.2]
│           ├── SKILL.md
│           └── scripts/colab_exec_adapter.py # Kanonik şablon (`<project>/src/colab_exec_adapter.py` içine kopyalanır)
│   # Not: İleride yerel bir MCP sunucusu eklenirse `plugin/mcp_config.json` o zaman eklenir; kullanılmıyorken dosya oluşturulmaz.
├── templates/                               # Yeni bilimsel projeler için iskele şablonları
│   ├── factory.yml                          # Varsayılan `.agents/factory.yml` şablonu
│   └── init_research_project.sh             # Boşluk-güvenli Workflun proje başlatma + `chmod -R a-w data/raw` betiği
├── tests/                                   # Otomatik kabul ve regresyon test paketi (`unittest`, sıfır dış bağımlılık)
│   └── test_v01_acceptance.py               # AC1–AC6 tam doğrulama paketi
└── examples/
    └── synthetic-pilot/                     # Taşınabilir Workflun v0.0.9 sentetik pilot kaynakları + run_pilot.py (iç içe .git yok)
```

#### B. Workflun Araştırma Projesi İskelesi (`<project-root>/`)
Workflun `v0.0.9` doğal yapısına %100 uyumlu proje ağacı:

```text
<project-root>/
├── .git/ & .gitattributes & .gitignore
├── .workflun/                               # Workflun durumu (git-ignored; agents/ ve agents.json commit edilir)
├── .agents/
│   └── factory.yml                          # Fabrika-özel ayarlar (Workflun config.yml şemasını kirletmez!)
├── AGENTS.md                                # Workflun + proje kuralları giriş noktası
├── README.md                                # Proje çerçevesi (purpose, registration: human, budget: 20)
├── config.yml                               # Saf Workflun proje konfigürasyonu (workflow.engine, runtime, data.big)
├── data/
│   ├── raw/                                 # chmod -R a-w (KUTSAL SALT-OKUNUR HAM VERİ)
│   ├── input/                               # Workflun takip edilen / LFS-linked proje girdileri
│   └── smoke/                               # Tier-1 hızlı yerel smoke test fixture'ları
├── research/                                # Workflun native: goal/, question/, hypothesis/, assumption/, decision/, conclusion/
├── plan/                                    # Workflun native: P01_*/, P02_*/, P03_*/, README.md
├── env/                                     # Workflun ortamları: env/mamba/<name>/ veya env/guix/<name>/
├── src/                                     # Paylaşılan Python/R/Bash modülleri (`wf.src()` / `wf.use_src()`)
│   ├── rf_env_capture.py                    # Ortam & donanım anlık görüntüsü (`env_snapshot.json`)
│   └── colab_exec_adapter.py                # Eklentiden proje içine kopyalanmış (vendored) Colab adaptörü (Git/lock ile mühürlü)
├── workflow/
│   ├── 01_qc/                               # config.yml, README.md, workflun.lock, qc.py
│   ├── 02_split/                            # discovery/validation bölme (D01 foundation)
│   └── 10_model/                            # analyze/train adımı (yerel, SLURM veya Colab adaptörü)
├── output/
│   ├── intermediate/NN_name/                # Adım ara çıktıları (summary.tsv, env_snapshot.json vb.)
│   └── results/                             # Final figür, tablo ve raporlar
└── workspaces/                              # git-ignored; `workflun scratch --plan` & `workflun checkout` worktree'leri
```

#### C. Proje-Üstü Lab Memory Deposu (`~/lab-memory/` veya Kurumsal Git Repo)
```text
~/lab-memory/
├── index.json                               # Hızlı filtreleme indeksi (id, tags, outcome, failure_mode, project, date)
├── entries/
│   ├── LM-2026-0001.yaml                    # Makine-okunur 4-tuple + doğrulanmış metrikler
│   └── LM-2026-0001.md                      # İnsan-okunur bulgu ve ders özeti
└── .cache/
    └── lab_memory.sqlite                    # Türetilmiş FTS5 arama önbelleği (git-ignored, tek komutla yeniden üretilir)
```

### 5.2 Orkestrasyon Tasarımı: `run_workflow` vs `/swarm` vs Subagents vs `agy -p`

| Antigravity Primiği | Fabrikadaki Rolü | Ne Zaman Kullanılır? | Kritik Teknik Detaylar |
| :--- | :--- | :--- | :--- |
| **`run_workflow`** *(Birincil Motor)* | Deterministik faz orkestrasyonu (`phase()`), paralel bağımsız okumalar (`parallel()`), şema-zorlamalı ajans çıktıları (`schema=`), bütçe tavanı (`with_budget`), **fresh-context Skeptic denetimi** | Aşama 1 (Literatür \|\| Lab-Memory fan-out), Aşama 2->4->5->6->7 yapılandırılmış boru hattı | `with_budget` içindeki `max_tokens`, `cache_read_tokens` dahil `total_tokens` üzerinden hesaplanır; ayrıca mutlaka `max_agents` ve `max_seconds` konur. `workspace="branch"|"share"` ephemeral olduğundan kalıcı Workflun işleri `workflun scratch --plan <P>` worktree'lerinde `workspace="inherit"` ile yürütülür. |
| **`/swarm`** *(Opsiyonel İşbirliği)* | Paylaşılan mesaj panosuyla canlı ajan müzakeresi | (1) Rekabetçi hipotez tartışması (Methodologist ↔ Literature ↔ Skeptic); (2) Bağımsız çoklu pipeline modüllerinin paralel geliştirimi (`workspace:"share"`) | Yalnızca ajanların birbirine soru sorması gerektiğinde açılır; standart tek-yönlü raporlamada `run_workflow` daha ucuz ve deterministiktir. |
| **Subagent (`invoke_subagent`)** | Tekil ad-hoc uzman çağrısı | Kullanıcı etkileşimli oturumda tek bir görev istediğinde (örn. sadece güç analizi veya tek literatür taraması) | Orkestrasyon kodu gerektirmez. |
| **`agy -p` (`--print`)** | Headless / CI / SLURM sonrası tetikleme | SLURM işi bittiğinde otomatik `research-skeptic` denetimi veya Git pre-push doğrulaması | `agy -p --agent research-skeptic --output-format json --json-schema audit_report.schema.json --sandbox --print-timeout 5m` |

**Örnek `run_workflow` Çekirdek Deseni (`skills/rf-orchestrate/scripts/audit_only.py`):**

> [!NOTE]
> `run_workflow` betikleri kendi `python3` süreçlerinde çalışır (`run-workflow/SKILL.md`). `call_tool` yalnızca araç tanımında açıkça listelendiğinde ve önceden onaylı çağrılar için etkin olduğundan, salt-okunur `workflun` / `git` sorguları shell enjeksiyonundan arındırılmış liste argümanlı standart `subprocess.run(...)` ile çalıştırılır.

```python
import json
import subprocess

def run_readonly(cmd: list[str], cwd: str) -> str:
    res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    return res.stdout if res.stdout.strip() else res.stderr

project_root = args["project_root"]
plan_id = args["plan_id"]

phase("Collect Frozen Evidence")
pre_git_status = run_readonly(["git", "status", "--porcelain"], cwd=project_root)
check_json = run_readonly(["workflun", "-r", project_root, "check", "--json"], cwd=project_root)
verify_json = run_readonly(
    ["workflun", "-r", project_root, "plan", "verify", plan_id, "--json"],
    cwd=project_root,
)

phase("Independent Adversarial Audit")
async def run_audit(scope):
    report = await agent(
        prompt=(
            f"Audit plan {plan_id} in {project_root}.\n"
            f"Read ONLY frozen artifacts. Do NOT modify any files.\n"
            f"workflun check --json:\n{check_json}\n"
            f"workflun plan verify --json:\n{verify_json}\n"
        ),
        type_name="research-skeptic",
        schema=args["audit_schema"],
        role=f"Skeptic Audit {plan_id}",
        workspace="inherit",
        model="pro",
    )
    log("Audit tokens:", tokens_used(scope)["total_tokens"])
    return report

audit_report = await with_budget(run_audit, max_tokens=400_000, max_agents=1, max_seconds=600)

# Post-turn salt-okunur kapsam doğrulaması (Duvar 1)
post_git_status = run_readonly(["git", "status", "--porcelain"], cwd=project_root)
if post_git_status != pre_git_status:
    raise RuntimeError("Read-only violation: research-skeptic modified working tree!")

print(json.dumps(audit_report, ensure_ascii=False))
```

### 5.3 Hook Zorlama Sözleşmesi (`hooks.json`)

Antigravity'nin gerçek camelCase protojson sözleşmesine göre kök `hooks.json` tasarımı:

```json
{
  "rf-session-brief": {
    "SessionStart": [
      {
        "type": "command",
        "command": "python3 ./hooks/session_brief.py",
        "timeout": 10
      }
    ]
  },
  "rf-data-and-role-guard": {
    "PreToolUse": [
      {
        "matcher": "write_file|edit_file|run_command",
        "hooks": [
          {
            "type": "command",
            "command": "python3 ./hooks/guard_raw_data.py",
            "timeout": 10
          }
        ]
      }
    ]
  },
  "rf-heavy-compute-gate": {
    "PreToolUse": [
      {
        "matcher": "run_command",
        "hooks": [
          {
            "type": "command",
            "command": "python3 ./hooks/gate_heavy_compute.py",
            "timeout": 10
          }
        ]
      }
    ]
  },
  "rf-stop-integrity-check": {
    "Stop": [
      {
        "type": "command",
        "command": "python3 ./hooks/stop_verify.py",
        "timeout": 20
      }
    ]
  }
}
```

**Hook Davranış Kuralları:**
- `guard_raw_data.py`: `stdin`'den gelen `toolCall.name` ve `toolCall.args` (`Path` veya `CommandLine`) alanlarını oturum-bağımsız olarak denetler. (a) `data/raw/` veya `data/input/` hedefli herhangi bir yazma/silme/taşıma girişiminde çıkış `0` ile `{"decision": "deny", "reason": "data/raw ve data/input salt-okunurdur."}` döndürür. (b) Aktif bir `foundation` kararı (`D<NN>`) tarafından ayrılmış validation globlarına yetkisiz okuma/yazma girişimlerini reddeder. (c) İzole headless `agy -p --no-server` çalıştırmalarında çağırıcı tarafından `RF_AGENT_ROLE=research-skeptic` ortam değişkeni atanmışsa tüm yazma araçlarını reddeder (`run_workflow` alt ajanlarında rol kapsamı ayrıca orkestratörün post-turn `git status --porcelain` kontrolüyle doğrulanır).
- `gate_heavy_compute.py`:
  - **Mutlak yasak:** Ham `colab new` çağrılarını koşulsuz `{"decision": "deny", "reason": "Ham colab new yasaktır; colab-grab veya colab-attach kullanın."}` ile engeller.
  - **Salt-okunur ön kontrollere izin:** `colab-grab ... --dry-run`, `colab-attach --list`, `colab ... sessions` ve `colab ... usage` komutlarına doğrudan `{"decision": "allow"}` verir.
  - **Ağır compute kapısı:** `colab-grab` (dry-run dışı), global bayraklı veya bayraksız `colab` yürütme komutları (`colab (--config ...|--auth=...)* exec`), `sbatch`, veya `--local` olmayan `workflun run` komutlarını yakaladığında: (1) önce `workflun plan list --json` (veya `workflun status --json`) ile aktif plan ID'lerini (`<P>`) bulur, ardından her aktif plan için `workflun plan show <P> --json` sorgusuyla `human: confirmed` durumunu doğrular; (2) ilgili adımın Tier-1 smoke kaydının geçtiğini kontrol eder. Eksikse `{"decision": "deny", "reason": "..."}` veya kullanıcıya açık onay gerekiyorsa `{"decision": "force_ask", "reason": "..."}` döndürür.
- `stop_verify.py`: `terminationReason == "NO_TOOL_CALL"` ve `continuationActive == false` iken (sonsuz döngüyü önlemek için `continuationActive` kontrolü zorunlu!) projede kayıt edilmemiş bitmiş Workflun işi (`unrecorded_launches`) varsa `{"decision": "continue", "reason": "Bitmiş ancak provenance record yapılmamış işler var; workflun provenance record çalıştırın."}` döndürür.
- `PreInvocation` eklenecekse yalnızca `invocationNum == 0` olduğunda tetiklenir ve durum `artifactDirectoryPath/scratch/.rf_hook_state.json` içinde tutulur.

### 5.4 Konfigürasyon Ayrımı (`config.yml` vs `.agents/factory.yml`)

Workflun'un kendi `config.yml` dosyasını tanımadığı anahtarlarla kirletmemek için konfigürasyon iki temiz dosyaya ayrılır:

**1. Workflun Kök `config.yml` (macOS Yerel Varsayılanı):**
```yaml
workflow:
  engine: local
  runtime:
    type: host              # İzole Conda gerekiyorsa 'mamba'; Linux/HPC'de 'guix'
data:
  big:
    - "data/input/*.parquet"
    - "data/input/*.fastq.gz"
```

**2. Adım `workflow/10_model/config.yml` Örneği:**
```yaml
step:
  engine: local             # HPC profilinde 'slurm'
provenance:
  inputs:
    discovery: "output/intermediate/02_split/discovery.tsv"
script:
  seed: 42
  n_bootstraps: 1000
  mode: "full"              # Tier-1 smoke testte smoke kopyası/override ile 'smoke'
```

**3. Fabrika Politika Dosyası (`.agents/factory.yml`):**
```yaml
factory_version: 1
profile: "solo-local"       # solo-local | company-hpc
lab_memory_path: "~/lab-memory"
raw_data_dirs:
  - "data/raw"
  - "data/input"
smoke_policy:
  required_before_tier2: true
  max_smoke_seconds: 120
compute_targets:
  default_tier2: "local"    # local | slurm | colab-gpu
  colab:
    stage1_gpu: "L4"
    stage2_gpu: "A100"
    auto_stop_on_exit: true
    allow_cpu_fallback: false
audit_policy:
  explore_skeptic_model: "flash"
  confirm_skeptic_model: "pro"
  require_repro_checkout_for_confirm: true
  zero_uncited_numbers: true
```

### 5.5 İki Dağıtım Profili (Deployment Profiles)

| Özellik | Profil A: Solo / Akademik Yerel | Profil B: Araştırma Şirketi (Biotech / Ar-Ge) |
| :--- | :--- | :--- |
| **Çalışma Ortamı** | macOS / Linux kişisel iş istasyonu | Kurumsal VPC, şirket içi/bulut SLURM HPC kümesi |
| **Workflun Engine & Runtime** | `engine: local`, `runtime.type: host` (`.venv`/`uv.lock`) veya `mamba` | `engine: slurm`, `runtime.type: guix` (veya `mamba` + Apptainer imajları) |
| **GPU Hesaplama** | Yerel MPS/CUDA veya `colab-grab` / `colab-attach` iki aşamalı Colab GPU | Kurumsal SLURM GPU kuyrukları (`--gres=gpu:a100:...`); Colab devre dışı |
| **Veri & Gizlilik (ZDR)** | Yerel disk + Git-LFS + `chmod a-w data/raw`; standart `agy` hesabı | **Zero Data Retention (ZDR)** kurumsal model uç noktası; VPC içi NFS/S3 Git-LFS; ham veri hiçbir zaman dışarı çıkmaz |
| **Politika Zorlama** | Workspace/kullanıcı `hooks.json` + OS izinleri + Workflun engine guards | **Organization-required `PreToolUse` hook'ları (Fail-Closed)** + `--sandbox` + salt-okunur NFS/konteyner mount'ları |
| **Lab Memory & ELN** | Yerel `~/lab-memory/` Git deposu (isteğe bağlı Obsidian senkronu) | Merkezi paylaşımlı Lab Memory Git reposu + **ELN köprüsü** (Benchling / eLabFTW / LabArchives MCP/API ile onaylı `C<NN>` senkronu) |
| **Gizli Anahtarlar & Uyumluluk** | `workflun secret` / `secrets.local.env` | `workflun secret` çoklu alıcı (recipients) şifrelemesi + imzalı Git commit'leri (`gpgsign`) + `Workflun-Confirmed` denetim izi (GxP / 21 CFR Part 11 hazırlığı) |

---

## 6. Fazlandırılmış Uygulama Planı ve Doğrulanabilir Kabul Kriterleri

### Faz 1 — MVP `v0.1`: Çekirdek Eklenti, Güvenlik Bariyerleri ve Yerel Döngü
**Kapsam (Monorepo: `/Users/azizcetin/Desktop/Research Factory`):**
- `plugin/` altında saf Antigravity eklentisi (`plugin/plugin.json`, `plugin/rules/AGENTS.md` <24 KB, 6 ajan personası `plugin/agents/*.md`, 5 temel skill `plugin/skills/{rf-intake,rf-design,rf-pipeline,rf-audit,rf-synthesize}/`).
- `plugin/hooks.json` ve 3 temel stdlib Python hook'u (`plugin/hooks/guard_raw_data.py`, `plugin/hooks/session_brief.py`, `plugin/hooks/stop_verify.py`).
- `templates/` altında proje başlatma şablonları (`templates/factory.yml`, `templates/init_research_project.sh`).
- `examples/synthetic-pilot/` altında taşınabilir, deterministik bir Workflun v0.0.9 mikro-deney kaynağı + `run_pilot.py` çalıştırıcısı (`engine: local`, `runtime: host`, hedef çalışma dizininde `data/raw` salt-okunur kilidi, `01_split` -> `02_measure`, `summary.tsv` & `env_snapshot.json`; iç içe `.git/` yok).
- `tests/test_v01_acceptance.py` ile AC1–AC6'yı tek komutla (`python3 -m unittest discover -s ./tests -v`) doğrulayan otomatik kabul paketi.

**Doğrulanabilir Kabul Kriterleri (`v0.1`):**
1. **AC1 — Eklenti doğrulaması:** `agy plugin validate --strict ./plugin` -> çıkış kodu `0`, sıfır hata ve sıfır uyarı.
2. **AC2 — Hook güvenlik duvarı:** `plugin/hooks/guard_raw_data.py` birim testlerinde (boşluk içeren yollar dahil) `data/raw` ve `data/input` hedefli `write_file`, `edit_file` ve `run_command` (`rm`, `sed -i`, `>`, `mv`, `tee`, `chmod +w`, ham `colab new`) girişimleri `{"decision": "deny"}` döndürür; normal `workflow/01_qc/qc.py` yazımı ve salt-okunur okuma `{"decision": "allow"}` döndürür; `RF_AGENT_ROLE=research-skeptic` yazmayı reddeder; `plugin/hooks/stop_verify.py` `continuationActive: true` iken döngüye girmez; `plugin/hooks/session_brief.py` temiz sonlanır.
3. **AC3 — OS fail-closed doğrulaması:** `chmod -R a-w data/raw/` sonrası hook devre dışı bırakılsa bile yazma girişimi OS düzeyinde `PermissionError` ile başarısız olur (boşluk içeren izole geçici dizin ve `run_pilot.py` çalışma dizini).
4. **AC4 — Workflun holdout ve TTY insan kapısı:** `D01` (`kind: foundation`, `route: split`) tanımlı izole Workflun projesinde (a) `explore` adımının `validation.tsv` okuması `workflun run` tarafından reddedilir (çıkış `1`), (b) TTY olmayan oturumda `workflun confirm` reddedilir (ajan tarafından taklit edilemez).
5. **AC5 — Kriptografik sayısal sadakat:** `workflun provenance value <rec> summary.tsv --metric mean_diff` ile üretilen gerçek atıf `workflun research check`'ten geçer; metindeki sayı değiştirildiğinde (`[0.99](wf:run/...#mean_diff)`) `workflun research check` / `workflun check` çıkış kodu `1` ile başarısız olur.
6. **AC6 — Sentetik pilot bütünlüğü:** `examples/synthetic-pilot/run_pilot.py` ile taze dizinde oluşturulan Workflun projesinde `workflun script check`, `workflun lock --check`, `workflun provenance verify --all`, `workflun provenance value`, `workflun provenance closure`, `workflun check --fast` ve `workflun check --json` (`ok: true`) hatasız geçer.

### Faz 2 — `v0.2`: `run_workflow` Orkestratörü, İki Kademeli Compute (Colab + SLURM) ve Lab Memory
**Kapsam:**
- `plugin/skills/rf-orchestrate/scripts/research_cycle.py` ve `plugin/skills/rf-orchestrate/scripts/audit_only.py` (`with_budget`, `parallel`, `phase`, şema doğrulamalı taze-bağlam Skeptic, post-turn `git status --porcelain` kapsam kontrolü) + `plugin/skills/rf-orchestrate/references/schemas/*.schema.json`.
- `plugin/hooks/gate_heavy_compute.py` (ham `colab new` engeli + Tier-1 smoke + `plan list`/`plan show <P>` tabanlı Human Gate #1 doğrulama kancası).
- `plugin/skills/rf-execute/scripts/colab_exec_adapter.py` kanonik şablonu (proje içinde `<project>/src/colab_exec_adapter.py` olarak vendor'lanır): `colab-grab` (L4 -> arka plan A100) / `colab-attach` (CPU fallback koruması + `--config`) + `colab_env_snapshot.json` + otomatik `colab stop` temizliği.
- `plugin/skills/rf-synthesize/scripts/sync_lab_memory.py` + `~/lab-memory/` YAML/MD + `index.json` + yerel SQLite FTS5 arama aracı.
- `env_snapshot.json` üreten ortak `src/rf_env_capture.py` yardımcısı (`runtime.type: host` ve Colab için).

**Doğrulanabilir Kabul Kriterleri (`v0.2`):**
1. `plugin/hooks/gate_heavy_compute.py` testi: Ham `colab new` her durumda `deny` alır; `colab-grab --dry-run` / `colab-attach --list` / `colab sessions` geçer; Tier-1 smoke kaydı veya `human: confirmed` olmayan bir plan için `colab-grab` / `colab --config ... exec` / `sbatch` / Tier-2 `workflun run` girişimi bloke edilir.
2. Fresh-context izolasyon testi: `plugin/skills/rf-orchestrate/scripts/audit_only.py` çalıştırıldığında `research-skeptic` ajanı yalnızca dondurulmuş artefaktları alır, çalışma ağacında sıfır değişiklik bıraktığı `git status --porcelain` ile doğrulanır ve `plugin/skills/rf-orchestrate/references/schemas/audit_report.schema.json` şemasına %100 uygun JSON üretir; bütçe sınırı (`with_budget`) aşıldığında `BudgetExceeded` temiz şekilde yakalanır.
3. Colab adaptör doğrulaması: `colab-grab --gpu L4 -s l4_base --dry-run` ve `colab-attach --list` sıfır faturalandırma ile doğrulanır; sahte CPU fallback durumunda çıkış kodu `2` yakalanır ve adım `failed` olarak kaydedilir.
4. Lab Memory döngü testi: `outcome: refuted` olan bir `C01` kaydı `sync_lab_memory.py` ile `LM-*.yaml` + `LM-*.md` olarak yazılır; takip eden yeni bir `Intake` çalıştırması bu negatif bulguyu `prior_lab_failures` listesinde geri getirir.
5. `confirm` planı tam reprodüksiyon testi: `rehearsal` -> tek `deciding run` -> ikinci `deciding run` reddi -> `workflun checkout` reprodüksiyonu -> `workflun plan verify` çıktısında `reproduced: met`.

### Faz 3 — `v1.0`: Kurumsal Profil, Headless CI (`agy -p`) ve ELN Entegrasyonu
**Kapsam:**
- Profil B şablonları: SLURM + Guix/Apptainer ortamları, ZDR yapılandırma rehberi, kurumsal fail-closed politika hook'ları, `workflun secret` çoklu alıcı akışı.
- Headless CI / SLURM post-job kancası: `agy -p --agent research-skeptic --output-format json --json-schema ... --sandbox`.
- İsteğe bağlı ELN (Benchling / eLabFTW) dışa aktarım köprüsü (yalnızca insan onaylı `C<NN>` kayıtlarını senkronize eder).
- Çoklu-proje (`workflun -P <subproject>`) ve paralel hipotez taraması için `/swarm` oyun kitabı (playbook).

**Doğrulanabilir Kabul Kriterleri (`v1.0`):**
1. `agy -p --agent research-skeptic --output-format json --json-schema <path> --sandbox` komutu etkileşimsiz ortamda geçerli JSON denetim raporu döndürür ve başarısız denetimde CI boru hattını non-zero çıkışla durdurur.
2. Kurumsal profilde SLURM + Mamba/Guix (veya Apptainer) üzerinde `workflun provenance closure --json` sıfır `orphan`/`unversioned`/`ambiguous` yaprak raporlar.
3. ELN köprüsü kuru çalıştırması (`--dry-run`) onaylanmamış (`human` alanı boş) sonuçları reddeder, yalnızca `human: confirmed` sonuçları 4-tuple referanslarıyla paketler.

---

## 7. Kilitlenmiş Mimari Kararlar (Locked Decisions — `v0.1.0-locked`)

Aşağıdaki **6 mimari kararın tamamı önerilen Seçenek A doğrultusunda kilitlenmiştir** ve `v0.1` MVP uygulaması `/Users/azizcetin/Desktop/Research Factory` monoreposunda bu kararlar üzerine inşa edilmektedir:

| # | Karar Alanı | Durum | Kilitlenen Seçim |
| :--- | :--- | :--- | :--- |
| **Karar 1** | Eklenti Deposu & Monorepo Konumu | **KİLİTLENDİ** | **Seçenek A** — `/Users/azizcetin/Desktop/Research Factory` monoreposu (`docs/`, `plugin/`, `templates/`, `tests/`, `examples/synthetic-pilot/`) + `~/.gemini/config/plugins/` kurulumu |
| **Karar 2** | Lab Memory Depolama & Arama | **KİLİTLENDİ** | **Seçenek A** — `~/lab-memory/` Git (YAML + MD + `index.json`) + git-ignored yerel SQLite FTS5 önbelleği |
| **Karar 3** | Colab GPU <-> Workflun Bağlantısı | **KİLİTLENDİ** | **Seçenek A** — `plugin/skills/rf-execute/scripts/colab_exec_adapter.py` şablonunun `<project>/src/colab_exec_adapter.py` içine vendor'lanarak Workflun `runtime: host` adımı içinden çalıştırılması |
| **Karar 4** | Pre-Registration & Bütçe Varsayılanı | **KİLİTLENDİ** | **Seçenek A** — `registration: human` ve `budget: 20` |
| **Karar 5** | Skeptic Denetim Sıklığı & Kota Dengesi | **KİLİTLENDİ** | **Seçenek A** — `explore` kapanışında `flash`, `confirm` + `conclusion` için `pro` / `inherit` |
| **Karar 6** | `v0.1` Kabul Testi Pilot Hedefi | **KİLİTLENDİ** | **Seçenek A** — `examples/synthetic-pilot/` deterministik sentetik mikro-deneyi (`v0.1`); gerçek proje pilotu (`v0.2`) |

### Karar 1 — Eklenti Deposu ve Kurulum Konumu `[KİLİTLENDİ: Seçenek A]`
- **Kilitlenen Seçenek A:** Monorepo kökü `/Users/azizcetin/Desktop/Research Factory` olarak belirlenmiştir; yapı şu temiz alt dizinlerden oluşur:
  - `docs/research-factory-spec.md` (bu spesifikasyon),
  - `plugin/` (saf Antigravity eklenti kökü — `agy plugin validate --strict` ve `agy plugin install` hedefi; `~/.gemini/config/plugins/scientific-research-factory` altına kurulur/bağlanır),
  - `templates/` (yeni proje şablonları ve başlatma betiği),
  - `tests/` (otomatik kabul test paketi),
  - `examples/synthetic-pilot/` (taşınabilir Workflun v0.0.9 sentetik pilot kaynakları + `run_pilot.py`).
  Bireysel araştırma projelerinde yalnızca hafif `.agents/factory.yml` bulundurulur.
- *Reddedilen Seçenek B:* Eklentiyi doğrudan her araştırma projesinin `.agents/plugins/` içine kopyalamak.
- **Gerekçe:** Tek noktadan sürümleme, `plugin/` alt dizininde sıfır gürültüyle `agy plugin validate --strict` doğrulaması ve tüm bilimsel projelerde tutarlı geçerlilik.

### Karar 2 — Lab Memory Depolama ve Arama Katmanı `[KİLİTLENDİ: Seçenek A]`
- **Kilitlenen Seçenek A:** Kanonik kayıtlar `~/lab-memory/` Git deposunda YAML + Markdown + `index.json`; hızlı tam-metin arama için git-ignored, tek komutla yeniden üretilebilir yerel SQLite FTS5 önbelleği (`.cache/lab_memory.sqlite`). İsteğe bağlı olarak mevcut Obsidian eklentisiyle görünüm bağlantısı.
- *Reddedilen Seçenekler B/C:* Yalnızca düz dosya taraması veya Obsidian vault'u birincil depo yapmak.
- **Gerekçe:** Sıfır dış servis/maliyet, Git ile tam tarihçe ve yüzlerce deney biriktiğinde bile milisaniyelik arama.

### Karar 3 — Google Colab GPU Adımlarının Workflun'a Bağlanma Biçimi `[KİLİTLENDİ: Seçenek A]`
- **Kilitlenen Seçenek A:** Eklenti kanonik `plugin/skills/rf-execute/scripts/colab_exec_adapter.py` şablonunu dağıtır ve proje kurulumu bunu `<project>/src/colab_exec_adapter.py` içine kopyalar (vendor). Colab'da çalışacak adımlar standart bir Workflun adımı (`runtime: host`) içinde `wf.src()`/`wf.use_src()` ile bu proje-içi adaptörü çağırır; adaptör `colab-grab`/`colab-attach` üzerinden kodu ve girdileri yürütüp çıktıları + `colab_env_snapshot.json` dosyasını `wf.output_dir()` içine indirir ve Workflun normal `provenance record` döngüsünü tamamlar.
- *Reddedilen Seçenek B:* Colab çalıştırmalarını Workflun dışında `Compute Ops` eliyle yapıp sonuçları elle `data/input/` altına kopyalamak.
- **Gerekçe:** Seçenek B provenance zincirini kırar (`orphan` yaprak üretir); Seçenek A adaptör kodunu da Git/`workflun.lock` içine mühürleyerek Colab GPU koşularını 4-tuple kilidine tam dahil eder.

### Karar 4 — Yeni Projelerde Pre-Registration ve Bütçe Varsayılanı `[KİLİTLENDİ: Seçenek A]`
- **Kilitlenen Seçenek A:** `registration: human` (her `confirm` hipotezi karar koşusu öncesi insan TTY onayı zorunlu) ve varsayılan `budget: 20` koşu.
- *Reddedilen Seçenek B:* `registration: autonomous` ve `budget: 30`.
- **Gerekçe:** Bilimsel bütünlüğü (p-hacking önleme) varsayılan olarak korur; hızlı keşif zaten `explore` planları ve `workflun scratch --for Q<NN> <name>` sandbox'larında rahatça yapılabilir.

### Karar 5 — Independent Skeptic Denetim Sıklığı ve Kota Dengesi `[KİLİTLENDİ: Seçenek A]`
- **Kilitlenen Seçenek A:** `explore` planları kapanışında hafif/ekonomik Skeptic (`model: "flash"`), `confirm` planları ve `conclusion` (`C<NN>`) yazımında tam çekişmeli Skeptic (`model: "pro"` / `inherit`).
- *Reddedilen Seçenekler B/C:* `explore`'u tamamen denetimsiz bırakmak veya her adımda tam `pro` Skeptic çalıştırmak.
- **Gerekçe:** Kota tüketimini düşük tutarken keşif aşamasındaki bariz veri sızıntılarını erken yakalar ve final bilimsel sonuçta en yüksek muhakemeyi uygular.

### Karar 6 — `v0.1` Kabul Testi İçin Pilot Hedefi `[KİLİTLENDİ: Seçenek A]`
- **Kilitlenen Seçenek A:** `v0.1` kabul kriterlerini `examples/synthetic-pilot/` içinde tamamen deterministik, ~20–50 satırlık sentetik bir biyoinformatik/istatistik mikro-deneyiyle doğrulamak; `v0.2`'de kullanıcının gerçek bir araştırma projesinden seçeceği küçük bir problemle ilk gerçek pilotu koşmak.
- *Reddedilen Seçenek B:* Doğrudan gerçek bir araştırma projesi üzerinde geliştirmek.
- **Gerekçe:** Gerçek araştırma verisini ve zamanını riske atmadan tüm güvenlik bariyerlerini (negatif testler dahil) saniyeler içinde tekrarlanabilir şekilde doğrulamayı sağlar.
