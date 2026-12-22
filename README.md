# Yerel Bilimsel Araştırma Fabrikası (Local Scientific Research Factory)

**Workflun `v0.0.9`** ve **Antigravity CLI (`agy`)** üzerine kurulu, sıfır ek platform maliyetli, yerel-öncelikli (local-first), insan onay kapılı ve çekişmeli denetimli (adversarial audit) bilimsel araştırma orkestrasyon fabrikası.

> **Kilitlenmiş Mimari Spesifikasyon (`SPEC-SRF-001`, `v0.1.0-locked`):**
> [docs/research-factory-spec.md](docs/research-factory-spec.md)

---

## Depo Düzeni (Monorepo)

```text
Research Factory/
├── README.md                          # Bu dosya
├── .gitignore                         # Python/macOS ve pilot çalışma zamanı hariç tutmaları
├── docs/
│   └── research-factory-spec.md       # Onaylanmış teknik spesifikasyon (SPEC-SRF-001, v0.1.0-locked)
├── plugin/                            # Saf Antigravity eklenti kökü (scientific-research-factory)
│   ├── plugin.json                    # Native Antigravity eklenti manifesti
│   ├── hooks.json                     # SessionStart, PreToolUse (data/raw & colab new koruması), Stop
│   ├── hooks/                         # Stdlib Python 3 güvenlik ve bütünlük kancaları
│   ├── rules/AGENTS.md                # Bilimsel fabrika kuralları (<24 KB)
│   ├── agents/                        # 6 uzman persona (Foreman, Literature, Methodologist, Engineer, Ops, Skeptic)
│   └── skills/                        # Progressive disclosure skilleri (rf-intake, rf-design, rf-pipeline, rf-audit, rf-synthesize)
├── templates/
│   ├── factory.yml                    # Varsayılan .agents/factory.yml şablonu
│   └── init_research_project.sh       # Yeni Workflun projesi başlatma + salt-okunur data/raw kurulum betiği
├── tests/
│   └── test_v01_acceptance.py         # AC1–AC6 otomatik kabul test paketi (stdlib unittest)
└── examples/
    └── synthetic-pilot/               # Taşınabilir Workflun v0.0.9 sentetik pilot kaynakları + run_pilot.py
```

---

## Eklenti Doğrulama ve Kurulum (`agy`)

> **Not:** Repo yolu boşluk içerdiği için (`Research Factory`), tüm shell komutlarında yolu çift tırnak içinde kullanın.

### 1. Katı Şema ve Yapı Doğrulaması (Strict Validation)
```bash
agy plugin validate --strict ./plugin
```

### 2. Eklentiyi Antigravity'ye Kurma / Etkinleştirme
```bash
# Doğrudan yerel eklenti dizininden kurulum (repo kökünden):
agy plugin install "$(pwd)/plugin"

# Kurulu eklentileri kontrol etme:
agy plugin list
```

*(Geliştirme sırasında canlı düzenleme için alternatif olarak sembolik bağ da kullanılabilir: `ln -s "$(pwd)/plugin" ~/.gemini/config/plugins/scientific-research-factory`)*

---

## `v0.1` Hızlı Başlangıç (Quickstart)

### 1. Tüm `v0.1` Kabul Testlerini Çalıştırma (AC1–AC6)
```bash
python3 -m unittest discover -s ./tests -v
```
Bu test paketi sırasıyla şunları doğrular:
- **AC1:** `agy plugin validate --strict` çıkış kodu `0` (sıfır hata/uyarı).
- **AC2:** `plugin/hooks/guard_raw_data.py`, `stop_verify.py` ve `session_brief.py` güvenlik/döngü testleri (boşluklu yollar dahil).
- **AC3:** `chmod -R a-w data/raw` ile OS düzeyinde fail-closed yazma koruması (hem geçici dizinde hem `run_pilot.py` çıktısında).
- **AC4:** Workflun `foundation` (`route: split`) holdout koruması ve non-TTY `workflun confirm` reddi.
- **AC5:** `workflun provenance value` kriptografik sayısal atıf doğrulaması (pozitif + kurcalanmış sayı negatif testi).
- **AC6:** `examples/synthetic-pilot/run_pilot.py` ile oluşturulan canlı Workflun projesinde `script check`, `lock --check`, `provenance verify --all`, `provenance closure`, `provenance value` ve `check --json` (`ok: true`).

### 2. Sentetik Pilot Projeyi Çalıştırma (`run_pilot.py`)
`examples/synthetic-pilot/` dizini GitHub uyumlu, taşınabilir kaynak dosyaları içerir (iç içe `.git/` veya çalışma zamanı artığı barındırmaz). Tam tekrarlanabilir Workflun `v0.0.9` pilot projesini tek komutla çalıştırabilirsiniz:

```bash
# Geçici dizinde uçtan uca çalıştırıp özet yazdırma:
python3 examples/synthetic-pilot/run_pilot.py

# Veya diskte incelemek üzere kalıcı bir Workflun çalışma dizini oluşturma:
python3 examples/synthetic-pilot/run_pilot.py --workdir "/tmp/synthetic-pilot-run"
cd "/tmp/synthetic-pilot-run"
workflun status
workflun brief --depth open
workflun provenance verify --all
workflun check --fast
```
`run_pilot.py` hedef dizinde yeni bir Workflun `v0.0.9` deposu kurar, `data/raw/` klasörünü OS düzeyinde `chmod -R a-w` ile salt-okunur kilitler, `G01/Q01/H01/D01/P01` kayıtlarını oluşturur ve `01_split -> 02_measure` adımlarını tam provenance ile doğrular.

*(İnsan onayı bekleyen `research/` ve `plan/` kayıtları yalnızca etkileşimli terminalinizden `workflun confirm <ID>` ile mühürlenebilir; ajanların TTY'si olmadığı için bu kapı yapısal olarak atlanamaz.)*

### 3. Yeni Bir Bilimsel Araştırma Projesi Başlatma
```bash
bash ./templates/init_research_project.sh "/path/to/new-research-project"
```
Betik yeni dizinde `workflun init`, `workflun add root`, macOS yerel `config.yml` (`engine: local`, `runtime.type: host`), `data/{raw,input,smoke}` ve `.agents/factory.yml` yapısını hazırlar; ham verinizi `data/raw/` içine koyduktan sonra `--lock-raw` (veya `chmod -R a-w data/raw`) ile salt-okunur kilitler.
