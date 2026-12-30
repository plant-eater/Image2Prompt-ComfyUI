import { app } from "../../scripts/app.js";

// Workflows speichern Feldwerte als Liste nach Position. Seit `variation` das Zusatzfeld
// „control after generate“ hat, steht dieses an Position 6, wo früher `match_size` (an/aus) stand.
// Alte Workflows bekommen den fehlenden Wert hier eingefügt, sonst verrutschen alle Felder dahinter.
const CONTROL_INDEX = 6;

app.registerExtension({
  name: "Image2Prompt.WorkflowMigration",
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== "Image2Prompt_ImageToKreaPrompt") return;
    const configure = nodeType.prototype.configure;
    nodeType.prototype.configure = function (info) {
      const values = info?.widgets_values;
      if (Array.isArray(values) && typeof values[CONTROL_INDEX] === "boolean") {
        info = { ...info, widgets_values: values.toSpliced(CONTROL_INDEX, 0, "randomize") };
      }
      return configure.call(this, info);
    };
  },
});
