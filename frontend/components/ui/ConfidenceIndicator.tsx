interface ConfidenceIndicatorProps {
  confidence: number;
}

export default function ConfidenceIndicator({ confidence }: ConfidenceIndicatorProps) {
  // Determine color based on confidence level
  const getConfidenceColor = () => {
    if (confidence >= 0.7) return 'text-green-500';
    if (confidence >= 0.4) return 'text-yellow-500';
    return 'text-red-500';
  };
  
  // Get descriptive text
  const getConfidenceText = () => {
    if (confidence >= 0.8) return 'High';
    if (confidence >= 0.6) return 'Good';
    if (confidence >= 0.4) return 'Moderate';
    if (confidence >= 0.2) return 'Low';
    return 'Very low';
  };
  
  return (
    <div className="flex items-center" title={`${Math.round(confidence * 100)}% confidence`}>
      <div className="h-2 w-8 bg-gray-200 rounded-full overflow-hidden">
        <div 
          className={`h-full ${getConfidenceColor().replace('text-', 'bg-')}`}
          style={{ width: `${Math.round(confidence * 100)}%` }}
        />
      </div>
      <span className={`ml-1 text-xs ${getConfidenceColor()}`}>
        {getConfidenceText()}
      </span>
    </div>
  );
}