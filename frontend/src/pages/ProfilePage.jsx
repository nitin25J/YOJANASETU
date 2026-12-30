import { useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  FormField,
  PrimaryButton,
  ProgressStepper,
  SearchableDistrictField,
  SecondaryButton,
  SelectField,
} from "../components/Controls";
import { Disclaimer, SectionHeader, StatusBadge, VerificationNotice } from "../components/Display";
import { useAppPreferences } from "../context/AppPreferencesContext";
import { api } from "../lib/api";
import {
  DISABILITY_OPTIONS,
  EDUCATION_OPTIONS,
  GENDER_OPTIONS,
  INDIAN_STATES,
  MARITAL_STATUS_OPTIONS,
  OCCUPATION_OPTIONS,
  OTHER_DISTRICT_OPTION,
  formatStateCode,
  getDistrictsForState,
  isListedDistrict,
} from "../lib/constants";
import { clearProfile, loadProfile, saveProfile } from "../lib/storage";

const STEPS = [
  { id: "basics", label: "Basics & location" },
  { id: "household", label: "Household & income" },
  { id: "details", label: "Additional details" },
  { id: "review", label: "Review & validate" },
];

const EMPTY_FORM = {
  age: "",
  state: "",
  district: "",
  district_other: "",
  annual_family_income: "",
  household_size: "",
  occupation: "",
  gender: "",
  marital_status: "",
  education_level: "",
  disability_status: "",
};

const VALID_STATE_CODES = new Set(INDIAN_STATES.map((s) => s.code));

const BASIC_REQUIRED_MESSAGES = {
  age: "Please enter your age (0–120 years).",
  state: "Please select your residential state or UT.",
  district: "Please enter your residential district.",
  district_other: "Please enter your residential district.",
};

function hydrateSavedForm(saved) {
  const merged = { ...EMPTY_FORM, ...(saved || {}) };
  if (merged.state && merged.district && merged.district !== OTHER_DISTRICT_OPTION) {
    if (!isListedDistrict(merged.state, merged.district)) {
      // Preserve previously saved custom/unlisted district inside "Other / Not listed"
      merged.district_other = merged.district_other || merged.district;
      merged.district = OTHER_DISTRICT_OPTION;
    }
  }
  return merged;
}

function getEffectiveDistrict(form) {
  if (form.district === OTHER_DISTRICT_OPTION) {
    return String(form.district_other ?? "").trim();
  }
  return String(form.district ?? "").trim();
}

function validateBasicField(field, value, formSnapshot) {
  if (field === "age") {
    const raw = String(value ?? "").trim();
    if (!/^\d+$/.test(raw)) {
      return BASIC_REQUIRED_MESSAGES.age;
    }
    const num = Number(raw);
    if (!Number.isInteger(num) || num < 0 || num > 120) {
      return BASIC_REQUIRED_MESSAGES.age;
    }
    return null;
  }
  if (field === "state") {
    const raw = String(value ?? "").trim();
    if (!raw || !VALID_STATE_CODES.has(raw)) {
      return BASIC_REQUIRED_MESSAGES.state;
    }
    return null;
  }
  if (field === "district") {
    const state = String(formSnapshot?.state ?? "").trim();
    const raw = String(value ?? "").trim();
    if (!raw) {
      return BASIC_REQUIRED_MESSAGES.district;
    }
    if (raw === OTHER_DISTRICT_OPTION) {
      return null;
    }
    if (state && !isListedDistrict(state, raw)) {
      return BASIC_REQUIRED_MESSAGES.district;
    }
    return null;
  }
  if (field === "district_other") {
    if (formSnapshot?.district === OTHER_DISTRICT_OPTION && String(value ?? "").trim() === "") {
      return BASIC_REQUIRED_MESSAGES.district_other;
    }
    return null;
  }
  return null;
}

function validateBasicDetails(form) {
  const errors = {};
  for (const field of ["age", "state", "district", "district_other"]) {
    const msg = validateBasicField(field, form[field], form);
    if (msg) errors[field] = msg;
  }
  return errors;
}

function serializeForApi(form) {
  const payload = {};
  if (form.age !== "" && form.age !== null && form.age !== undefined) {
    const num = Number(form.age);
    payload.age = Number.isNaN(num) ? form.age : num;
  }
  if (form.annual_family_income !== "" && form.annual_family_income !== null && form.annual_family_income !== undefined) {
    const num = Number(form.annual_family_income);
    payload.annual_family_income = Number.isNaN(num) ? form.annual_family_income : num;
  }
  if (form.household_size !== "" && form.household_size !== null && form.household_size !== undefined) {
    const num = Number(form.household_size);
    payload.household_size = Number.isNaN(num) ? form.household_size : num;
  }
  const effectiveDistrict = getEffectiveDistrict(form);
  if (effectiveDistrict !== "") {
    payload.district = effectiveDistrict;
  }
  for (const key of ["state", "occupation", "gender", "marital_status", "education_level", "disability_status"]) {
    if (form[key] && String(form[key]).trim() !== "") {
      payload[key] = String(form[key]).trim();
    }
  }
  return payload;
}

export function ProfilePage() {
  const navigate = useNavigate();
  const { t } = useAppPreferences();
  const [step, setStep] = useState(0);
  const steps = useMemo(
    () => [
      { id: "basics", label: t("citizenProfile.progress.basics") },
      { id: "household", label: t("citizenProfile.progress.household") },
      { id: "details", label: t("citizenProfile.progress.details") },
      { id: "review", label: t("citizenProfile.progress.review") },
    ],
    [t],
  );
  const [stepDirection, setStepDirection] = useState("forward");
  const [hasChangedStep, setHasChangedStep] = useState(false);
  const [form, setForm] = useState(() => hydrateSavedForm(loadProfile()));
  const [basicErrors, setBasicErrors] = useState({});
  const [validation, setValidation] = useState(null);
  const [validating, setValidating] = useState(false);
  const [apiError, setApiError] = useState("");
  const [confirmClear, setConfirmClear] = useState(false);
  const ageRef = useRef(null);
  const stateRef = useRef(null);
  const districtRef = useRef(null);
  const districtOtherRef = useRef(null);

  const stateDistricts = useMemo(() => getDistrictsForState(form.state), [form.state]);

  const fieldErrors = useMemo(() => {
    const map = {};
    if (validation?.validation_errors) {
      validation.validation_errors.forEach((err) => {
        map[err.field] = err.message;
      });
    }
    return { ...map, ...basicErrors };
  }, [validation, basicErrors]);

  function focusBasicField(field) {
    const refs = {
      age: ageRef,
      state: stateRef,
      district: districtRef,
      district_other: districtOtherRef,
    };
    const targetRef = refs[field];
    if (targetRef?.current) {
      targetRef.current.focus();
    }
  }

  function updateField(field, value) {
    let next = { ...form, [field]: value };
    // Changing State / UT must always reset previously selected District
    if (field === "state" && value !== form.state) {
      next = { ...next, district: "", district_other: "" };
    } else if (field === "district" && value !== OTHER_DISTRICT_OPTION) {
      next = { ...next, district_other: "" };
    }
    setForm(next);
    saveProfile(next);
    setApiError("");

    setBasicErrors((prev) => {
      if (Object.keys(prev).length === 0) return prev;
      const updated = { ...prev };
      if (field === "state" && value !== form.state) {
        delete updated.district;
        delete updated.district_other;
      }
      if (field === "district" && value !== OTHER_DISTRICT_OPTION) {
        delete updated.district_other;
      }
      if (field in BASIC_REQUIRED_MESSAGES && updated[field]) {
        const nextErr = validateBasicField(field, value, next);
        if (!nextErr) {
          delete updated[field];
        } else {
          updated[field] = nextErr;
        }
      }
      return updated;
    });
  }

  function ensureBasicDetailsValid() {
    const errors = validateBasicDetails(form);
    if (Object.keys(errors).length > 0) {
      setBasicErrors(errors);
      const firstInvalid = ["age", "state", "district", "district_other"].find((f) => errors[f]);
      if (step !== 0) {
        setStepDirection("back");
        setHasChangedStep(true);
        setStep(0);
        setTimeout(() => focusBasicField(firstInvalid), 0);
      } else {
        focusBasicField(firstInvalid);
      }
      return false;
    }
    setBasicErrors({});
    return true;
  }

  async function runValidation() {
    setValidating(true);
    setApiError("");
    try {
      const payload = serializeForApi(form);
      const res = await api.validateProfile(payload);
      setValidation(res);
      return res;
    } catch (err) {
      setApiError(err.message);
      return null;
    } finally {
      setValidating(false);
    }
  }

  async function goToStep(target) {
    if (target === step) return;
    if (target > 0 && !ensureBasicDetailsValid()) {
      return;
    }
    setStepDirection(target > step ? "forward" : "back");
    setHasChangedStep(true);
    setConfirmClear(false);
    if (target === 3) {
      await runValidation();
    }
    setStep(target);
  }

  async function handleDiscover() {
    if (!ensureBasicDetailsValid()) {
      return;
    }
    const res = await runValidation();
    if (res && res.valid) {
      saveProfile(form);
      navigate("/discover");
    }
  }

  function handleReset() {
    clearProfile();
    setForm({ ...EMPTY_FORM });
    setBasicErrors({});
    setValidation(null);
    setApiError("");
    setConfirmClear(false);
    setStep(0);
  }

  function handleStepSubmit(e) {
    e.preventDefault();
    if (step < 3) {
      goToStep(step + 1);
    } else if (!validating && !(validation && !validation.valid)) {
      handleDiscover();
    }
  }

  const stateOptions = INDIAN_STATES.map((s) => ({ value: s.code, label: `${s.name} (${s.code})` }));
  const localizeOptLabel = (val) => {
    const key = `citizenProfile.options.${val}`;
    const translated = t(key);
    return translated === key ? val : translated;
  };
  const localizeOptions = (opts) =>
    opts.map((opt) => ({
      value: typeof opt === "string" ? opt : opt.value,
      label: localizeOptLabel(typeof opt === "string" ? opt : opt.label),
    }));

  return (
    <>
      <div className="page-band profile-page-band">
        <div className="container-profile">
          <SectionHeader
            as="h1"
            eyebrow={`${t("citizenProfile.eyebrowPrefix")} ${step + 1} ${t("citizenProfile.eyebrowOf")}`}
            title={t("citizenProfile.pageTitle")}
            description={t("citizenProfile.pageDesc")}
          />
        </div>
      </div>

      <div className="container-profile">
        <ProgressStepper steps={steps} currentStep={step} onStepClick={goToStep} />

        <div className="profile-card-shell">
          <span className="profile-card-side-glow" aria-hidden="true" />
          <span className="profile-card-border" aria-hidden="true">
            <span className="profile-card-sheen" />
          </span>
          <form className="surface profile-card" onSubmit={handleStepSubmit} noValidate>
          <div
            key={step}
            className={
              hasChangedStep
                ? stepDirection === "back"
                  ? "step-panel-back"
                  : "step-panel-forward"
                : undefined
            }
          >
          {step === 0 && (
            <div>
              <div className="profile-section-head">
                <h2>{t("citizenProfile.step1.title")}</h2>
                <p>{t("citizenProfile.step1.desc")}</p>
              </div>
              <div className="form-grid">
                <FormField
                  id="age"
                  label={t("citizenProfile.step1.ageLabel")}
                  type="number"
                  min={0}
                  max={120}
                  step={1}
                  inputMode="numeric"
                  placeholder={t("citizenProfile.step1.agePlaceholder")}
                  value={form.age}
                  onChange={(v) => updateField("age", v)}
                  hint={t("citizenProfile.step1.ageHint")}
                  error={fieldErrors.age ? t("citizenProfile.validation.age") : undefined}
                  required
                  inputRef={ageRef}
                />
                <SelectField
                  id="state"
                  label={t("citizenProfile.step1.stateLabel")}
                  value={form.state}
                  onChange={(v) => updateField("state", v)}
                  options={stateOptions}
                  placeholder={t("citizenProfile.step1.statePlaceholder")}
                  error={fieldErrors.state ? t("citizenProfile.validation.state") : undefined}
                  required
                  inputRef={stateRef}
                />
                <SearchableDistrictField
                  id="district"
                  label={t("citizenProfile.step1.districtLabel")}
                  districts={stateDistricts}
                  otherOption={OTHER_DISTRICT_OPTION}
                  value={form.district}
                  otherValue={form.district_other}
                  disabled={!form.state || !VALID_STATE_CODES.has(form.state)}
                  onSelect={(v) => updateField("district", v)}
                  onOtherChange={(v) => updateField("district_other", v)}
                  hint={t("citizenProfile.step1.districtHint")}
                  error={fieldErrors.district ? t("citizenProfile.validation.district") : undefined}
                  otherError={fieldErrors.district_other ? t("citizenProfile.validation.district") : undefined}
                  fullWidth
                  required
                  inputRef={districtRef}
                  otherInputRef={districtOtherRef}
                />
              </div>
            </div>
          )}

          {step === 1 && (
            <div>
              <div className="profile-section-head">
                <h2>{t("citizenProfile.step2.title")}</h2>
                <p>{t("citizenProfile.step2.desc")}</p>
              </div>
              <div className="form-grid">
                <FormField
                  id="annual_family_income"
                  label={t("citizenProfile.step2.incomeLabel")}
                  type="number"
                  min={0}
                  step="any"
                  inputMode="decimal"
                  placeholder={t("citizenProfile.step2.incomePlaceholder")}
                  value={form.annual_family_income}
                  onChange={(v) => updateField("annual_family_income", v)}
                  hint={t("citizenProfile.step2.incomeHint")}
                  error={fieldErrors.annual_family_income}
                />
                <FormField
                  id="household_size"
                  label={t("citizenProfile.step2.sizeLabel")}
                  type="number"
                  min={1}
                  max={50}
                  step={1}
                  inputMode="numeric"
                  placeholder={t("citizenProfile.step2.sizePlaceholder")}
                  value={form.household_size}
                  onChange={(v) => updateField("household_size", v)}
                  hint={t("citizenProfile.step2.sizeHint")}
                  error={fieldErrors.household_size}
                />
                <SelectField
                  id="occupation"
                  label={t("citizenProfile.step2.occLabel")}
                  value={form.occupation}
                  onChange={(v) => updateField("occupation", v)}
                  options={localizeOptions(OCCUPATION_OPTIONS)}
                  placeholder={t("citizenProfile.selectPlaceholder")}
                  hint={t("citizenProfile.step2.occHint")}
                  error={fieldErrors.occupation}
                  fullWidth
                />
              </div>
            </div>
          )}

          {step === 2 && (
            <div>
              <div className="profile-section-head">
                <h2>{t("citizenProfile.step3.title")}</h2>
                <p>{t("citizenProfile.step3.desc")}</p>
              </div>
              <div className="form-grid">
                <SelectField
                  id="gender"
                  label={t("citizenProfile.step3.genderLabel")}
                  value={form.gender}
                  onChange={(v) => updateField("gender", v)}
                  options={localizeOptions(GENDER_OPTIONS)}
                  placeholder={t("citizenProfile.selectPlaceholder")}
                  error={fieldErrors.gender}
                />
                <SelectField
                  id="marital_status"
                  label={t("citizenProfile.step3.maritalLabel")}
                  value={form.marital_status}
                  onChange={(v) => updateField("marital_status", v)}
                  options={localizeOptions(MARITAL_STATUS_OPTIONS)}
                  placeholder={t("citizenProfile.selectPlaceholder")}
                  error={fieldErrors.marital_status}
                />
                <SelectField
                  id="education_level"
                  label={t("citizenProfile.step3.eduLabel")}
                  value={form.education_level}
                  onChange={(v) => updateField("education_level", v)}
                  options={localizeOptions(EDUCATION_OPTIONS)}
                  placeholder={t("citizenProfile.selectPlaceholder")}
                  error={fieldErrors.education_level}
                />
                <SelectField
                  id="disability_status"
                  label={t("citizenProfile.step3.disabilityLabel")}
                  value={form.disability_status}
                  onChange={(v) => updateField("disability_status", v)}
                  options={localizeOptions(DISABILITY_OPTIONS)}
                  placeholder={t("citizenProfile.selectPlaceholder")}
                  hint={t("citizenProfile.step3.disabilityHint")}
                  error={fieldErrors.disability_status}
                />
              </div>
            </div>
          )}

          {step === 3 && (
            <div>
              <div className="profile-section-head">
                <h2>{t("citizenProfile.step4.title")}</h2>
                <p>{t("citizenProfile.step4.desc")}</p>
              </div>

              {apiError && (
                <div style={{ marginBottom: 16 }}>
                  <VerificationNotice tone="red" title={t("citizenProfile.step4.serviceUnavailable")}>
                    {apiError}
                  </VerificationNotice>
                </div>
              )}

              {validating && <p className="text-muted" style={{ marginBottom: 16 }}>{t("citizenProfile.step4.validating")}</p>}

              {validation && !validation.valid && (
                <div className="notice-enter" style={{ display: "flex", flexDirection: "column", gap: 12, marginBottom: 20 }}>
                  {validation.conflicts?.map((c, i) => (
                    <VerificationNotice key={i} tone="red" title={t("citizenProfile.step4.conflictTitle")}>
                      {c.message}
                    </VerificationNotice>
                  ))}
                  {validation.validation_errors?.map((e, i) => (
                    <VerificationNotice key={i} tone="amber" title={`${t("citizenProfile.step4.checkFieldPrefix")} ${e.field}`}>
                      {e.message}
                    </VerificationNotice>
                  ))}
                </div>
              )}

              {validation && validation.valid && (
                <div className="notice-enter" style={{ marginBottom: 20 }}>
                  <VerificationNotice tone="teal" title={t("citizenProfile.step4.validatedTitle")}>
                    {validation.next_action}
                  </VerificationNotice>
                </div>
              )}

              <div className="review-grid">
                {[
                  [t("citizenProfile.step4.keys.age"), form.age ? `${form.age} ${t("citizenProfile.step4.yearsSuffix")}` : null],
                  [t("citizenProfile.step4.keys.state"), form.state ? formatStateCode(form.state) : null],
                  [t("citizenProfile.step4.keys.district"), getEffectiveDistrict(form) || null],
                  [
                    t("citizenProfile.step4.keys.annual_family_income"),
                    form.annual_family_income !== ""
                      ? `INR ${Number(form.annual_family_income).toLocaleString("en-IN")} / ${t("citizenProfile.step4.incomePerYear")}`
                      : null,
                  ],
                  [t("citizenProfile.step4.keys.household_size"), form.household_size || null],
                  [t("citizenProfile.step4.keys.occupation"), form.occupation ? localizeOptLabel(form.occupation) : null],
                  [t("citizenProfile.step4.keys.gender"), form.gender ? localizeOptLabel(form.gender) : null],
                  [t("citizenProfile.step4.keys.marital_status"), form.marital_status ? localizeOptLabel(form.marital_status) : null],
                  [t("citizenProfile.step4.keys.education_level"), form.education_level ? localizeOptLabel(form.education_level) : null],
                  [t("citizenProfile.step4.keys.disability_status"), form.disability_status ? localizeOptLabel(form.disability_status) : null],
                ].map(([label, val]) => (
                  <div key={label} className="review-item">
                    <div className="review-key">{label}</div>
                    <div className="review-val">
                      {val ? (
                        val
                      ) : (
                        <StatusBadge status="UNKNOWN" label={t("citizenProfile.step4.unknownBadge")} tone="neutral" />
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
          </div>

          <div className="action-bar">
            <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
              {step > 0 ? (
                <SecondaryButton onClick={() => { setConfirmClear(false); goToStep(step - 1); }}>
                  {t("citizenProfile.buttons.previous")}
                </SecondaryButton>
              ) : confirmClear ? (
                <>
                  <SecondaryButton size="sm" onClick={handleReset}>
                    {t("citizenProfile.buttons.confirmClear")}
                  </SecondaryButton>
                  <SecondaryButton size="sm" variant="ghost" onClick={() => setConfirmClear(false)}>
                    {t("citizenProfile.buttons.cancel")}
                  </SecondaryButton>
                </>
              ) : (
                <SecondaryButton variant="ghost" onClick={() => setConfirmClear(true)}>
                  {t("citizenProfile.buttons.clearAnswers")}
                </SecondaryButton>
              )}
            </div>

            <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
              {step < 3 ? (
                <PrimaryButton type="submit">
                  {step === 2 ? t("citizenProfile.buttons.reviewProfile") : t("citizenProfile.buttons.continue")}
                </PrimaryButton>
              ) : (
                <>
                  {confirmClear ? (
                    <>
                      <SecondaryButton size="sm" onClick={handleReset}>
                        {t("citizenProfile.buttons.confirmClear")}
                      </SecondaryButton>
                      <SecondaryButton size="sm" variant="ghost" onClick={() => setConfirmClear(false)}>
                        {t("citizenProfile.buttons.cancel")}
                      </SecondaryButton>
                    </>
                  ) : (
                    <SecondaryButton onClick={() => setConfirmClear(true)} variant="ghost">
                      {t("citizenProfile.buttons.reset")}
                    </SecondaryButton>
                  )}
                  <PrimaryButton
                    type="submit"
                    disabled={validating || (validation && !validation.valid)}
                  >
                    {t("citizenProfile.buttons.discoverSchemes")}
                  </PrimaryButton>
                </>
              )}
            </div>
          </div>
        </form>
        </div>

        <Disclaimer>{t("citizenProfile.disclaimer")}</Disclaimer>
      </div>
    </>
  );
}
