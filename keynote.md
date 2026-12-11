# Keynote: RenovAIte – Technischer Proof of Concept

> Sprechnotizen für die Präsentation des Notebooks `notebooks/renovation_demo.ipynb`.
> Umfang: ca. 10–15 Minuten + Live-Demo. Jeder Abschnitt entspricht einem Abschnitt im Notebook.

---

## Einstieg (ca. 1 Minute)

Unser Ziel ist ein agentisches KI-System, das Laien bei Hausrenovierungen unterstützt.
Heute zeigen wir **kein fertiges Produkt**, sondern einen kleinen technischen Proof of Concept.

Die Kernfrage der Demo lautet:

> **Wie speichern, verarbeiten und nutzen wir heterogene und unstrukturierte Daten
> so, dass spätere KI-Agenten über einen gemeinsamen Data Access Layer darauf zugreifen können?**

Wir demonstrieren das an einem konkreten Beispiel: **einer Badezimmer-Renovierung**.
Der Datenfluss im Notebook:

**Rohdaten → Object Storage → Information Extraction → PostgreSQL → Retrieval → Memory → Kostenschätzung**

Wichtig einordnen: Wir implementieren **bewusst keine Agenten** (Planner, Legal Adviser,
Communicator) und kein LLM. Es geht um die Datenarchitektur, nicht um die KI-Anwendung.

---

## Abschnitt 1 – Einführung und Setup

**Was drin ist:**
- Architekturübersicht direkt im Notebook.
- Verbindungsaufbau und Erreichbarkeitsprüfung beider Infrastruktur-Komponenten:
  - **PostgreSQL 17 mit pgvector** (relationale Daten, JSONB, Vektorsuche)
  - **SeaweedFS** mit S3-kompatibler API (Object Storage)
- Beispieldaten: 3 Baustellenbilder, 3 Textdokumente, 1 CSV mit 10 Kostenpositionen.

**Kernaussage:** Das Notebook zeigt von der ersten Zelle an belegbar, dass PostgreSQL
und SeaweedFS tatsächlich laufen – inklusive Versions- und Extension-Check.

---

## Abschnitt 2 – Data Ingestion und Object Storage

**Was drin ist:**
- Upload der Originalbilder und -dokumente über **boto3** in einen SeaweedFS-Bucket
  (`renovaite-demo`) – echte S3-Operationen: PutObject, GetObject, ListObjects.
- Sinnvolle **Object Keys** pro Projekt (`projects/proj-bad-001/images/...`).
- Metadaten (Titel, Typ, Größe, SHA-256) landen in PostgreSQL, nicht die Dateien selbst.
- Download eines Bildes über seinen Object Key mit **SHA-256-Integritätsprüfung** und
  Anzeige im Notebook.

**Kernaussage:** Originale Dateien gehören in den Object Storage, nur Metadaten und
Verweise (Object Keys) in die relationale Datenbank. Ein lokaler Ordner wäre hier
keine gültige Architektur – wir nutzen SeaweedFS bewusst über die S3-Schnittstelle.

---

## Abschnitt 3 – Information Extraction und Datenmodellierung

**Was drin ist:**
- Bilder: einfache Bildstatistiken plus **simulierte Annotationen** – im Notebook klar
  gekennzeichnet, es kommt **kein Vision-Modell** zum Einsatz.
- Dokumente: Text wird **aus SeaweedFS** gelesen, normalisiert und für die Suche vorbereitet.
- Beides läuft in ein gemeinsames **Pydantic-Modell** (`RenovationProject`):
  Raumtyp, sichtbare Zustände, Renovierungsanforderungen, Flächen, Unsicherheiten.
- Das Ergebnis wird als **JSONB** in PostgreSQL gespeichert.

**Kernaussage:** Aus unstrukturierten Daten wird validierte, strukturierte Information –
mit Pydantic als Vertragsmodell zwischen Extraktion und Datenbank.

---

## Abschnitt 4 – PostgreSQL und JSONB

**Was drin ist:**
- Ein minimales Schema mit fünf Tabellen: `projects`, `documents`, `cost_items`,
  `knowledge_chunks`, `memories`.
- Relationale Spalten für stabile Strukturen, **Fremdschlüssel** für Beziehungen,
  **JSONB** für flexible, extrahierte Attribute.
- Live-SQL-Abfragen: Projekt abrufen, JSONB-Felder abfragen, Dokumente eines Projekts
  auflisten, Kosten nach Kategorie filtern.

**Kernaussage:** PostgreSQL deckt beide Welten ab – strenge relationale Integrität
dort, wo das Modell feststeht, und flexible JSONB-Strukturen dort, wo Agenten später
offene Ergebnisse ablegen.

---

## Abschnitt 5 – Embeddings, Vector Search und Hybrid Search

**Was drin ist:**
- Dokumente werden in Chunks zerlegt und mit einem **lokalen Embedding-Modell**
  (sentence-transformers, 384 Dimensionen, keine externe API) vektorisiert.
- Embeddings liegen in PostgreSQL über die Extension **pgvector**.
- **Vector Search** (semantisch): z. B. „Welche Probleme können durch Feuchtigkeit
  hinter Badezimmerfliesen entstehen?" – mit Ähnlichkeitsscores.
- **SQL Search** (exakt): „Welche Kosten entstehen für Wandfliesen?" – deterministisch
  über SQL, nicht über Vektoren.
- **Hybrid Search**: Kombination aus PostgreSQL Full-Text Search und pgvector,
  mit Reranking.

**Kernaussage:** Kein Suchverfahren passt auf alles: SQL für exakte strukturierte
Werte, Vektorsuche für Bedeutung, Hybrid für Robustheit. Genau diese Kombination
macht PostgreSQL+pgvector für RenovAIte stark – ein separates Vektorsystem brauchen
wir auf dieser Größenordnung nicht. (GraphRAG: kurz begründen, warum es hier keinen
Mehrwert bringt – siehe Abschnitt 8.)

---

## Abschnitt 6 – Memory Management mit LangGraph

**Was drin ist:**
- **Short-Term Memory**: ein simpler regelbasierter Gesprächszustand wird über den
  LangGraph **PostgresSaver** (Checkpointer) mit Thread-ID in PostgreSQL gespeichert –
  und nach „Neustart" vollständig wiederhergestellt.
- **Long-Term Memory**: die Nutzerpräferenz „hochwertige Materialien" liegt im
  LangGraph **PostgresStore** und wird in einer **neuen Unterhaltung mit anderer
  Thread-ID** wieder geladen.
- Memory-Konzepte an Beispielen: Short-Term / Long-Term versus
  episodisch / semantisch / prozedural – zwei unterschiedliche Klassifikationsdimensionen.

**Kernaussage:** Dieselbe PostgreSQL-Instanz ist auch unser Memory-Backend. Spätere
Agenten (Planner, Legal Adviser, Communicator) könnten über den gemeinsamen Data
Access Layer auf dieselben Projektinformationen und Erinnerungen zugreifen –
implementieren tun wir das heute bewusst nicht.

---

## Abschnitt 7 – Zusammenspiel: Beispielhafte Kostenschätzung

**Was drin ist:** Der zentrale Moment der Demo. In einem Durchlauf:
1. Projekt aus PostgreSQL laden.
2. Baustellenbilder aus **SeaweedFS** holen.
3. Extrahierte Informationen aus **PostgreSQL** lesen.
4. Technikdokumente per **Hybrid Search** durchsuchen (z. B. DIN 18534 zur Abdichtung).
5. Kostendaten per **SQL** abrufen.
6. Nutzerpräferenz aus dem **Long-Term Memory** berücksichtigen
   → teurere Materialwahl (Porzellansteingut in Premiumqualität).
7. **Deterministische Berechnung in Python** – kein LLM erfindet Preise.
   Ergebnis: **4.400,49 €** Gesamtkosten.

Jede Kostenposition ist in einer Tabelle mit **Menge, Material-, Arbeits- und
Gesamtkosten sowie Datenquelle bzw. Annahme** zurückführbar. Unsicherheiten sind
explizit markiert.

**Kernaussage:** Der Wert der Architektur zeigt sich erst im Zusammenspiel: fünf
Komponenten, eine nachvollziehbare, reproduzierbare Antwort.

---

## Abschnitt 8 – Kritische Architekturbetrachtung (Auswertung)

**Was drin ist:** Eine sachliche Bewertung statt weiterer Implementierung. Die
wichtigsten Antworten in Kürze:

- **PostgreSQL als Zentrum**, weil es relational, JSONB und Vektorsuche in einem
  System mit Transaktionen vereint.
- **JSONB** für flexible Agenten- und Extraktionsergebnisse; relationale Spalten für
  das, was fest ist.
- **pgvector statt separater Vektordatenbank**: weniger Betriebskomplexität, für
  unsere Datenmenge völlig ausreichend; OpenSearch wäre erst bei großen Skalen,
  ausgefeilten Ranking- und Analyse-Bedürfnissen sinnvoll.
- **SeaweedFS als Object Storage**: S3-API, selbst hostbar, ressourcenschonend;
  Grenzen gegenüber MinIO/AWS S3 (Versioning, IAM-Feinheiten) sind dokumentiert.
- **Object Storage ≠ Data Lake**: Wir speichern Rohobjekte, aber noch keine
  tabellarischen, versionierten Datasets. Parquet/Iceberg/Dremio lohnen sich erst,
  wenn historische Analysen über viele Projekte dazukommen.
- **LangGraph Checkpointing**: starke Wiederherstellbarkeit mit einfachen Mitteln;
  Grenze bleibt, dass State-Logik weiterhin selbst gestaltet werden muss.
- **Kein GraphRAG**: unsere Wissensbasis ist klein und dokumentförmig; ein Knowledge
  Graph lohnt erst bei vielen verknüpften Entitäten (Materialien, Normen, Gewerke).

---

## Abschluss (ca. 1 Minute)

Wir haben gezeigt:

1. Originale Dateien liegen versionierbar im **Object Storage** – nicht in der Datenbank.
2. **PostgreSQL** ist das operationale Zentrum: relationale Daten, JSONB, Vektoren, Memory.
3. **Retrieval** funktioniert mehrstufig: SQL, Vektor, Hybrid.
4. **Memory** überdauert Neustarts und Gesprächsgrenzen – persistent in PostgreSQL.
5. Alles läuft über einen **gemeinsamen Data Access Layer**, auf dem später unsere
   Agenten aufsetzen.
6. Und: Für unseren heutigen Anwendungsfall brauchen wir **keinen Data Lake, kein
   OpenSearch und kein GraphRAG** – diese Entscheidungen haben wir bewusst begründet.

**Leitprinzip der Demo:** So wenig Komplexität wie möglich, so viel technische
Substanz wie nötig.

---

## Hinweise für die Live-Demo

- Notebook vorher einmal komplett ausführen (Run All), Embedding-Modell ist dann gecacht.
- Bei Zeitknappheit kürzbar: Abschnitt 3 (Extraction) und 4 (SQL-Beispiele) zusammenfassen.
- Gut für Fragen des Professors: Abschnitt 5 (Retrieval-Fragen) und Abschnitt 8 (Begründungen).
- Die Zahl **4.400,49 €** ist reproduzierbar – bei Bedarf gerne erneut ausführen.
