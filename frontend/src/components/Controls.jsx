import { useEffect, useId, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";

export function PrimaryButton({ to, children, className = "", size = "", ...props }) {
  const cls = `btn btn-primary ${size === "sm" ? "btn-sm" : ""} ${className}`.trim();
  if (to) {
    return (
      <Link to={to} className={cls} {...props}>
        {children}
      </Link>
    );
  }
  return (
    <button type={props.type || "button"} className={cls} {...props}>
      {children}
    </button>
  );
}

export function SecondaryButton({ to, children, className = "", size = "", variant = "secondary", ...props }) {
  const base = variant === "ghost" ? "btn btn-ghost" : "btn btn-secondary";
  const cls = `${base} ${size === "sm" ? "btn-sm" : ""} ${className}`.trim();
  if (to) {
    return (
      <Link to={to} className={cls} {...props}>
        {children}
      </Link>
    );
  }
  return (
    <button type={props.type || "button"} className={cls} {...props}>
      {children}
    </button>
  );
}

export function FormField({
  id,
  label,
  hint,
  error,
  type = "text",
  value,
  onChange,
  placeholder,
  min,
  max,
  step,
  fullWidth = false,
  inputMode,
  required = false,
  inputRef,
}) {
  return (
    <div className={`field ${fullWidth ? "field-full" : ""}`}>
      <label className="field-label" htmlFor={id}>
        {label}
        {required && (
          <span aria-hidden="true" style={{ color: "var(--color-red)" }}>
            {" "}*
          </span>
        )}
      </label>
      <input
        ref={inputRef}
        id={id}
        name={id}
        type={type}
        className={`input ${error ? "input-error" : ""}`}
        value={value ?? ""}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        min={min}
        max={max}
        step={step}
        inputMode={inputMode}
        required={required}
        aria-required={required || undefined}
        aria-invalid={Boolean(error)}
      />
      {hint && !error && <span className="field-hint">{hint}</span>}
      {error && <span className="field-error" role="alert">{error}</span>}
    </div>
  );
}

export function SelectField({
  id,
  label,
  hint,
  error,
  value,
  onChange,
  options,
  placeholder = "Select an option (optional)",
  fullWidth = false,
  required = false,
  inputRef,
}) {
  return (
    <div className={`field ${fullWidth ? "field-full" : ""}`}>
      <label className="field-label" htmlFor={id}>
        {label}
        {required && (
          <span aria-hidden="true" style={{ color: "var(--color-red)" }}>
            {" "}*
          </span>
        )}
      </label>
      <select
        ref={inputRef}
        id={id}
        name={id}
        className={`select ${error ? "input-error" : ""}`}
        value={value ?? ""}
        onChange={(e) => onChange(e.target.value)}
        required={required}
        aria-required={required || undefined}
        aria-invalid={Boolean(error)}
      >
        <option value="">{placeholder}</option>
        {options.map((opt) => {
          const optVal = typeof opt === "string" ? opt : opt.value;
          const optLabel = typeof opt === "string" ? opt : opt.label;
          return (
            <option key={optVal} value={optVal}>
              {optLabel}
            </option>
          );
        })}
      </select>
      {hint && !error && <span className="field-hint">{hint}</span>}
      {error && <span className="field-error" role="alert">{error}</span>}
    </div>
  );
}

export function SearchableDistrictField({
  id = "district",
  label,
  hint,
  error,
  otherError,
  districts = [],
  otherOption = "Other / Not listed",
  value = "",
  otherValue = "",
  disabled = false,
  onSelect,
  onOtherChange,
  fullWidth = false,
  required = false,
  inputRef,
  otherInputRef,
}) {
  const listboxId = useId();
  const containerRef = useRef(null);
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(-1);

  // Close dropdown on outside click
  useEffect(() => {
    function handleOutside(e) {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setOpen(false);
        setQuery("");
        setActiveIndex(-1);
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, []);

  // Close menu if disabled or state changes (districts reference changes)
  useEffect(() => {
    setOpen(false);
    setQuery("");
    setActiveIndex(-1);
  }, [disabled, districts]);

  const filteredDistricts = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return districts;
    return districts.filter((d) => d.name.toLowerCase().includes(q));
  }, [districts, query]);

  // All selectable options: filtered official districts + trailing "Other / Not listed"
  const options = useMemo(
    () => [
      ...filteredDistricts.map((d) => ({ key: d.code, name: d.name, isOther: false })),
      { key: "__other__", name: otherOption, isOther: true },
    ],
    [filteredDistricts, otherOption],
  );

  function chooseOption(optionName) {
    onSelect(optionName);
    setOpen(false);
    setQuery("");
    setActiveIndex(-1);
  }

  function handleInputChange(e) {
    const text = e.target.value;
    setQuery(text);
    setOpen(true);
    setActiveIndex(0);
    if (text === "" && value) {
      onSelect("");
    }
  }

  function handleKeyDown(e) {
    if (disabled) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      if (!open) {
        setOpen(true);
        setActiveIndex(0);
      } else {
        setActiveIndex((i) => (i + 1) % options.length);
      }
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      if (!open) {
        setOpen(true);
        setActiveIndex(options.length - 1);
      } else {
        setActiveIndex((i) => (i <= 0 ? options.length - 1 : i - 1));
      }
    } else if (e.key === "Enter" && open) {
      e.preventDefault();
      const chosen = activeIndex >= 0 ? options[activeIndex] : options[0];
      if (chosen) chooseOption(chosen.name);
    } else if (e.key === "Escape" && open) {
      e.preventDefault();
      setOpen(false);
      setQuery("");
      setActiveIndex(-1);
    }
  }

  const displayValue = open ? query : value;
  const activeOptionId =
    open && activeIndex >= 0 && options[activeIndex]
      ? `${listboxId}-opt-${options[activeIndex].key}`
      : undefined;

  return (
    <div className={`field ${fullWidth ? "field-full" : ""}`}>
      <label className="field-label" htmlFor={id}>
        {label}
        {required && (
          <span aria-hidden="true" style={{ color: "var(--color-red)" }}>
            {" "}*
          </span>
        )}
      </label>

      <div className="combobox" ref={containerRef}>
        <div className="combobox-input-wrap">
          <input
            ref={inputRef}
            id={id}
            name={id}
            type="text"
            role="combobox"
            aria-autocomplete="list"
            aria-expanded={open}
            aria-controls={listboxId}
            aria-activedescendant={activeOptionId}
            aria-required={required || undefined}
            aria-invalid={Boolean(error)}
            required={required}
            disabled={disabled}
            autoComplete="off"
            className={`input combobox-input ${error ? "input-error" : ""}`}
            placeholder={
              disabled
                ? "Select State / UT first"
                : "Search and select your district"
            }
            value={displayValue}
            onFocus={() => {
              if (!disabled) {
                setOpen(true);
                setQuery("");
              }
            }}
            onClick={() => {
              if (!disabled && !open) {
                setOpen(true);
                setQuery("");
              }
            }}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
          />
          <button
            type="button"
            className="combobox-toggle"
            aria-label={open ? "Close district options" : "Open district options"}
            aria-expanded={open}
            disabled={disabled}
            tabIndex={-1}
            onClick={() => {
              if (disabled) return;
              if (open) {
                setOpen(false);
                setQuery("");
              } else {
                setOpen(true);
                setQuery("");
                inputRef?.current?.focus();
              }
            }}
          >
            <svg
              className={`combobox-chevron ${open ? "open" : ""}`}
              width="16"
              height="16"
              viewBox="0 0 16 16"
              fill="none"
              aria-hidden="true"
            >
              <path
                d="M4 6L8 10L12 6"
                stroke="currentColor"
                strokeWidth="1.6"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </button>
        </div>

        {open && !disabled && (
          <ul
            id={listboxId}
            role="listbox"
            aria-label="Districts"
            className="combobox-menu"
          >
            {filteredDistricts.length === 0 && (
              <li className="combobox-empty" role="presentation">
                No matching district found. Choose &ldquo;{otherOption}&rdquo; below.
              </li>
            )}
            {options.map((opt, idx) => {
              const isSelected = value === opt.name;
              const isActive = idx === activeIndex;
              return (
                <li
                  key={opt.key}
                  id={`${listboxId}-opt-${opt.key}`}
                  role="option"
                  aria-selected={isSelected}
                  className={`combobox-option ${isSelected ? "selected" : ""} ${isActive ? "active" : ""} ${opt.isOther ? "combobox-option-other" : ""}`}
                  onMouseDown={(e) => {
                    e.preventDefault();
                    chooseOption(opt.name);
                  }}
                  onMouseEnter={() => setActiveIndex(idx)}
                >
                  <span>{opt.name}</span>
                  {!opt.isOther && <span className="combobox-code">{opt.key}</span>}
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {hint && !error && <span className="field-hint">{hint}</span>}
      {error && <span className="field-error" role="alert">{error}</span>}

      {value === otherOption && !disabled && (
        <div className="custom-district-wrap">
          <FormField
            id={`${id}-custom`}
            label="Enter your district name"
            placeholder="Type your district name"
            value={otherValue}
            onChange={onOtherChange}
            error={otherError}
            required={required}
            inputRef={otherInputRef}
          />
        </div>
      )}
    </div>
  );
}

export function ProgressStepper({ steps, currentStep, onStepClick }) {
  const activeStep = steps[currentStep];
  const fillFraction =
    steps.length > 1 ? Math.min(1, Math.max(0, currentStep / (steps.length - 1))) : 0;

  return (
    <div className="stepper-wrap">
      <ol className="stepper-connected" aria-label="Form progress">
        <span className="stepper-track" aria-hidden="true">
          <span
            className="stepper-track-fill"
            style={{ transform: `scaleX(${fillFraction})` }}
          />
        </span>
        {steps.map((step, idx) => {
          const isActive = idx === currentStep;
          const isDone = idx < currentStep;
          return (
            <li key={step.id} className="stepper-connected-li">
              <button
                type="button"
                className={`stepper-connected-btn ${isActive ? "active" : ""} ${isDone ? "done" : ""}`}
                aria-current={isActive ? "step" : undefined}
                onClick={() => onStepClick(idx)}
              >
                <span className="stepper-circle">
                  {isDone ? (
                    <>
                      <span className="sr-only">{idx + 1}</span>
                      <svg width="13" height="13" viewBox="0 0 14 14" fill="none" aria-hidden="true">
                        <path
                          d="M3 7.2L5.8 10L11 4.4"
                          stroke="currentColor"
                          strokeWidth="2.1"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        />
                      </svg>
                    </>
                  ) : (
                    idx + 1
                  )}
                </span>
                <span className="stepper-connected-label">{step.label}</span>
              </button>
            </li>
          );
        })}
      </ol>
      {activeStep && (
        <p className="stepper-mobile-caption" aria-hidden="true">
          Step {currentStep + 1} of {steps.length} · <strong>{activeStep.label}</strong>
        </p>
      )}
    </div>
  );
}
