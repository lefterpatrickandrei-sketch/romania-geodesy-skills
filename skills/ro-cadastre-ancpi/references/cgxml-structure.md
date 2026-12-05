# CGXML structure (field inventory)

Source: one real ANCPI export, `FILEVERSION = 3.0 export`,
`OPERATIONTYPE = GENERAL_CADASTRE`, inspected 2026-12-05 with personal values
redacted. Fields not present in that file (e.g. building tables) are **not
listed**. Extend this file from the next real file you inspect, and record its
version.

No XML namespace. Root `<CGXML>`. Each child element is one table row with
scalar children.

| Table | Fields seen | Notes |
|---|---|---|
| `FileDescription` | FILENAME, EXPORTDATE, FILEVERSION, OPERATIONTYPE, FILEID | Read first: version + operation type |
| `Address` | ADDRESSID, SIRSUP, SIRUTA, INTRAVILAN, ZIPCODE (+ street fields, **personal**) | `SIRSUP` = parent UAT SIRUTA code. Use it to confirm the location |
| `Land` | LANDID, CADSECTOR, ADDRESSID, MEASUREDAREA, PARCELLEGALAREA, ISNEW, FILEID, BUILDINGLEGALAREA, NOTES, E2IDENTIFIER, PAPERCADNO, PAPERLBNO, TOPONO, CADGENNO | Areas in m². `PAPERCADNO`/`PAPERLBNO` = old paper cadastral / land-book numbers |
| `Parcel` | PARCELID, LANDID, NUMBER, MEASUREDAREA, USECATEGORY, INTRAVILAN, TAXVALUE, LANDPLOTNO (tarla), PARCELNO, NOTES, E2IDENTIFIER, PAPERCADNO, PAPERLBNO, TOPONO, CADGENNO | One row per use-category parcel |
| `Points` | POINTID, IMMOVABLEID, NO, X, Y | **X held Easting in this file.** Ordered by NO |
| `Person` | PERSONID, ADDRESSID, FIRSTNAME, LASTNAME, ISPHYSICAL, IDCODE, FILEID, REGISTRATIONID | **Personal data. IDCODE = CNP.** Never output |
| `Deed` | DEEDID, DEEDNUMBER, DEEDDATE, DEEDTYPE (e.g. ACT_NOTARIAL), AUTHORITY, NOTES, FILEID | Legal acts |
| `Registration` | REGISTRATIONID, REGISTRATIONTYPE (e.g. INTAB), RIGHTTYPE (e.g. PROPRIETATE), DEEDID, TITLE, QUOTATYPE, ACTUALQUOTA (e.g. 1/1), COMMENTS, LBPARTNO, POSITION, APPNO, APPDATE | Land-book entries |
| `RegistrationXEntity` | REGISTRATIONXENTITYID, REGISTRATIONID, LANDID | Links registrations to lands |

## Parsing tips

- Parse with any XML library. Group `Points` by `IMMOVABLEID`, sort by `NO`,
  and build a ring. The last point is usually **not** repeated.
- Values are strings; areas can be integers (rounded m²).
- Booleans are `true`/`false` strings.
- Empty elements (`<SIRUTA></SIRUTA>`) are common. Don't treat them as zero.
- Validate against the official XSD if you get it from ANCPI/OCPI; this
  inventory is descriptive, not normative.
